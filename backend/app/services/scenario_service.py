"""Service layer for What-if Scenario Lab reusing existing METROFLOW engines."""

import math
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.core.frequency_optimizer import FrequencyOptimizationConfig, FrequencyOptimizer
from app.core.schedule_optimizer import ScheduleConfig, ScheduleOptimizer
from app.models import LineStation, MetroLine, Ridership, Scenario, ScenarioResult
from app.utils.exceptions import OptimizationFailureError
from ml.predict import DemandPredictor
from ml.preprocessing import load_ridership_history

SAVED_MODELS_DIR = Path("ml/saved_models")


def _period_to_hours(time_period: str) -> tuple[int, int]:
    mapping = {
        "morning_peak": (7, 11),
        "midday": (11, 16),
        "evening_peak": (17, 21),
        "full_day": (5, 23),
    }
    return mapping.get(time_period, (5, 23))


def _build_scenario_demand(
    db: Session,
    scenario: Scenario,
    start_hour: int,
    end_hour: int,
) -> dict[int, float]:
    freq_opt = FrequencyOptimizer()
    base_demand = freq_opt._get_hourly_line_demand(db, scenario.line_id, start_hour, end_hour)

    if scenario.demand_source == "forecast" and (SAVED_MODELS_DIR / "best_demand_model.joblib").exists():
        station_ids = [
            row[0]
            for row in db.query(LineStation.station_id)
            .filter(LineStation.line_id == scenario.line_id)
            .distinct()
            .all()
        ]
        if station_ids:
            predictor = DemandPredictor.from_saved_dir(SAVED_MODELS_DIR)
            hist_df = load_ridership_history(db=db)
            forecast_by_hour: dict[int, float] = {h: 0.0 for h in range(start_hour, end_hour + 1)}
            # Aggregate 24h ML forecasts across stations on the line
            any_forecast = False
            for sid in station_ids:
                stn_hist = hist_df[hist_df["station_id"] == sid].tail(48)
                if stn_hist.empty:
                    continue
                any_forecast = True
                preds = predictor.predict_station_horizon(sid, stn_hist, horizon_hours=24)
                for p in preds:
                    h = int(p["forecast_timestamp"][11:13])
                    if start_hour <= h <= end_hour:
                        forecast_by_hour[h] += float(p["predicted_demand"]) * 0.55
            if any_forecast:
                base_demand = {
                    h: round(max(100.0, forecast_by_hour[h]), 1)
                    for h in range(start_hour, end_hour + 1)
                }

    return {
        h: round(val * scenario.demand_multiplier, 1)
        for h, val in base_demand.items()
    }


def execute_scenario(db: Session, scenario: Scenario) -> ScenarioResult:
    """Execute What-if scenario using FrequencyOptimizer & ScheduleOptimizer."""
    if scenario.min_headway > scenario.max_headway:
        raise OptimizationFailureError("min_headway cannot exceed max_headway")

    start_hour, end_hour = _period_to_hours(scenario.time_period)
    scaled_demand = _build_scenario_demand(db, scenario, start_hour, end_hour)

    freq_opt = FrequencyOptimizer()
    freq_cfg = FrequencyOptimizationConfig(
        line_id=scenario.line_id,
        scenario_name=scenario.scenario_name,
        train_capacity=scenario.train_capacity,
        target_load_factor=scenario.target_load_factor,
        max_available_trains=scenario.available_fleet,
        min_headway_minutes=scenario.min_headway,
        max_headway_minutes=scenario.max_headway,
        operating_start_hour=start_hour,
        operating_end_hour=end_hour,
    )
    opt_out = freq_opt.optimize(db, freq_cfg, persist=False, demand_override=scaled_demand)

    recs = opt_out["hourly_recommendations"]
    avg_opt_freq = round(sum(r["recommended_trains_per_hour"] for r in recs) / len(recs), 2)
    avg_opt_headway = round(sum(r["recommended_headway_minutes"] for r in recs) / len(recs), 2)
    avg_wait = opt_out["comparison"]["optimized"]["avg_waiting_time_minutes"]
    avg_load_ratio = opt_out["comparison"]["optimized"]["avg_load_ratio"]
    peak_load_ratio = max(r["estimated_load_ratio"] for r in recs)
    peak_fleet_req = max(r["fleet_trains_in_circulation"] for r in recs)

    baseline_headway = freq_opt._get_baseline_headway(db, scenario.line_id)
    baseline_freq = round(60.0 / max(baseline_headway, 1.0), 2)

    # Validate slot schedule feasibility via ScheduleOptimizer
    hourly_targets = {r["hour"]: r["recommended_trains_per_hour"] for r in recs}
    slot_schedule = None
    feasibility = "Feasible"
    try:
        sched_cfg = ScheduleConfig(
            slot_duration_minutes=5,
            min_headway_minutes=max(5, int(math.ceil(scenario.min_headway))),
            max_headway_minutes=max(5, int(math.floor(scenario.max_headway))),
            max_available_trains=scenario.available_fleet,
            round_trip_minutes=int(round(opt_out["constraints_applied"]["round_trip_minutes"])),
            operating_start_hour=start_hour,
            operating_end_hour=end_hour,
        )
        slot_schedule = ScheduleOptimizer().optimize(hourly_targets, sched_cfg)
    except OptimizationFailureError:
        feasibility = "Infeasible (Schedule Constraints)"

    if feasibility == "Feasible" and peak_load_ratio > 1.0:
        feasibility = "Over-Capacity Warning"
    if peak_fleet_req > scenario.available_fleet:
        feasibility = "Infeasible (Fleet Limit)"

    result = ScenarioResult(
        scenario_id=scenario.id,
        baseline_frequency=baseline_freq,
        optimized_frequency=avg_opt_freq,
        baseline_headway=baseline_headway,
        optimized_headway=avg_opt_headway,
        estimated_waiting_time=avg_wait,
        estimated_load_ratio=avg_load_ratio,
        fleet_requirement=peak_fleet_req,
        feasibility_status=feasibility,
        result_metadata={
            "hourly_recommendations": recs,
            "comparison": opt_out["comparison"],
            "constraints_applied": opt_out["constraints_applied"],
            "schedule_summary": {
                "total_departures": slot_schedule["total_departures"] if slot_schedule else 0,
                "realized_min_headway": slot_schedule["realized_min_headway_minutes"] if slot_schedule else None,
                "realized_max_headway": slot_schedule["realized_max_headway_minutes"] if slot_schedule else None,
            },
            "operating_cost": None,
            "operating_cost_note": "Unavailable (no verified financial unit-cost inputs)",
            "is_simulated": True,
        },
    )
    db.add(result)
    scenario.status = "completed"
    db.commit()
    db.refresh(result)
    return result
