"""Train frequency optimization engine (formula + exact HiGHS MILP)."""

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from sqlalchemy.orm import Session

from app.models import (
    LineStation,
    MetroLine,
    OptimizationResult,
    OptimizationRun,
    Ridership,
    StationConnection,
    TrainSchedule,
)
from app.utils.decorators import measure_execution_time
from app.utils.exceptions import OptimizationFailureError


@dataclass(frozen=True)
class FrequencyOptimizationConfig:
    """Configurable operational parameters for train frequency optimization."""

    line_id: int
    scenario_name: str = "Optimized Frequency Scenario"
    train_capacity: int = 1200
    target_load_factor: float = 0.75
    max_available_trains: int = 24
    min_headway_minutes: float = 3.0
    max_headway_minutes: float = 20.0
    operating_start_hour: int = 5
    operating_end_hour: int = 23
    round_trip_minutes: float | None = None
    waiting_cost_weight: float = 12.0
    overcrowding_penalty_weight: float = 5.0
    operating_cost_per_train: float = 100.0


class OptimizerBase(ABC):
    """Abstract base class for METROFLOW mathematical optimizers."""

    @abstractmethod
    def optimize(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        """Run optimization and return structured results with explanations."""


class FrequencyOptimizer(OptimizerBase):
    """Optimizes hourly train frequencies and headways using exact MILP."""

    PROTOTYPE_LABEL = "Simulated optimization output (prototype operational assumptions)"

    def _estimate_line_round_trip_minutes(self, db: Session, line_id: int) -> float:
        conns = db.query(StationConnection).filter(StationConnection.line_id == line_id).all()
        if not conns:
            return 90.0
        # Sum directional travel times; divide by 2 if both directions are present, then *2 + turnaround
        total_dir = sum(c.travel_time_minutes for c in conns)
        one_way = total_dir / 2.0 if len(conns) > 2 else total_dir
        return max(30.0, round(one_way * 2.0 + 10.0, 1))

    def _get_hourly_line_demand(
        self, db: Session, line_id: int, start_hour: int, end_hour: int
    ) -> dict[int, float]:
        station_ids = [
            row[0]
            for row in db.query(LineStation.station_id)
            .filter(LineStation.line_id == line_id)
            .distinct()
            .all()
        ]
        if not station_ids:
            raise OptimizationFailureError(f"No stations found for line_id={line_id}")

        rows = (
            db.query(Ridership.timestamp, Ridership.entries)
            .filter(Ridership.station_id.in_(station_ids))
            .all()
        )
        hourly_totals: dict[int, list[int]] = {h: [] for h in range(start_hour, end_hour + 1)}
        if rows:
            # Group by (date, hour) across all stations on the line
            by_date_hour: dict[tuple[str, int], int] = {}
            for ts, entries in rows:
                h = ts.hour
                if start_hour <= h <= end_hour:
                    key = (ts.strftime("%Y-%m-%d"), h)
                    by_date_hour[key] = by_date_hour.get(key, 0) + int(entries)
            for (_, h), total in by_date_hour.items():
                hourly_totals[h].append(total)

        # Fallback if line has no RTI ridership (e.g., Pink Line under construction)
        demand_by_hour: dict[int, float] = {}
        for h in range(start_hour, end_hour + 1):
            vals = hourly_totals[h]
            if vals:
                # Peak directional corridor load ≈ 55% of total line boardings
                demand_by_hour[h] = round((sum(vals) / len(vals)) * 0.55, 1)
            else:
                # Minimal baseline demand for unlaunched corridor demonstration
                demand_by_hour[h] = 1500.0 if 8 <= h <= 10 or 17 <= h <= 20 else 600.0
        return demand_by_hour

    def _get_baseline_headway(self, db: Session, line_id: int) -> float:
        scheds = db.query(TrainSchedule).filter(TrainSchedule.line_id == line_id).all()
        pos = [s.headway_minutes for s in scheds if s.headway_minutes > 0]
        return round(sum(pos) / len(pos), 2) if pos else 10.0

    @staticmethod
    def initial_formula_frequency(demand_per_hour: float, capacity: int, load_factor: float) -> int:
        """Compute initial unconstrained trains/hour: N = ceil(P / (C * L))."""
        usable = max(1.0, capacity * load_factor)
        return max(1, int(math.ceil(demand_per_hour / usable)))

    @measure_execution_time
    def optimize(
        self,
        db: Session,
        config: FrequencyOptimizationConfig,
        persist: bool = True,
        demand_override: dict[int, float] | None = None,
    ) -> dict[str, Any]:
        """Solve exact discrete frequency MILP and compare against baseline."""
        line = db.query(MetroLine).filter(MetroLine.id == config.line_id).first()
        if line is None:
            raise OptimizationFailureError(f"MetroLine id={config.line_id} not found")

        if config.min_headway_minutes <= 0 or config.max_headway_minutes < config.min_headway_minutes:
            raise OptimizationFailureError("Invalid min/max headway configuration")

        round_trip = config.round_trip_minutes or self._estimate_line_round_trip_minutes(
            db, config.line_id
        )
        min_freq = max(1, int(math.ceil(60.0 / config.max_headway_minutes)))
        max_headway_freq = int(math.floor(60.0 / config.min_headway_minutes))
        max_fleet_freq = max(1, int(math.floor((config.max_available_trains * 60.0) / round_trip)))
        max_freq = max(min_freq, min(max_headway_freq, max_fleet_freq))

        demand_by_hour = (
            demand_override
            if demand_override is not None
            else self._get_hourly_line_demand(
                db, config.line_id, config.operating_start_hour, config.operating_end_hour
            )
        )
        hours = sorted(demand_by_hour.keys())
        freq_options = list(range(min_freq, max_freq + 1))

        # Binary one-hot decision variables z_{t, k} for hour index t and frequency k
        n_hours = len(hours)
        n_opts = len(freq_options)
        n_vars = n_hours * n_opts

        c_obj = np.zeros(n_vars, dtype=float)
        usable_cap = config.train_capacity * config.target_load_factor

        for t_idx, h in enumerate(hours):
            p_t = demand_by_hour[h]
            for k_idx, k in enumerate(freq_options):
                var_idx = t_idx * n_opts + k_idx
                headway = 60.0 / k
                avg_wait = headway / 2.0
                unmet_demand = max(0.0, p_t - k * usable_cap)
                cost = (
                    config.waiting_cost_weight * avg_wait
                    + config.overcrowding_penalty_weight * (unmet_demand / 100.0)
                    + config.operating_cost_per_train * k
                )
                c_obj[var_idx] = cost

        # Exactly one frequency option selected per operating hour
        A_eq = np.zeros((n_hours, n_vars), dtype=float)
        for t_idx in range(n_hours):
            A_eq[t_idx, t_idx * n_opts : (t_idx + 1) * n_opts] = 1.0
        b_eq = np.ones(n_hours, dtype=float)

        result = milp(
            c=c_obj,
            integrality=np.ones(n_vars, dtype=int),
            bounds=Bounds(lb=0, ub=1),
            constraints=LinearConstraint(A_eq, b_eq, b_eq),
        )
        if not result.success:
            raise OptimizationFailureError(f"MILP solver failed: {result.message}")

        baseline_headway = self._get_baseline_headway(db, config.line_id)
        baseline_freq = max(1, int(round(60.0 / baseline_headway)))

        hourly_recommendations: list[dict[str, Any]] = []
        base_waits, opt_waits = [], []
        base_loads, opt_loads = [], []
        base_trains_total, opt_trains_total = 0, 0
        base_served, opt_served = 0.0, 0.0

        for t_idx, h in enumerate(hours):
            p_t = demand_by_hour[h]
            chosen_k = freq_options[0]
            for k_idx, k in enumerate(freq_options):
                if result.x[t_idx * n_opts + k_idx] > 0.5:
                    chosen_k = k
                    break

            formula_k = self.initial_formula_frequency(
                p_t, config.train_capacity, config.target_load_factor
            )
            headway = round(60.0 / chosen_k, 2)
            avg_wait = round(headway / 2.0, 2)
            offered_cap = chosen_k * config.train_capacity
            load_ratio = round(p_t / offered_cap, 4) if offered_cap > 0 else 0.0
            trains_needed = int(math.ceil(chosen_k * (round_trip / 60.0)))

            # Baseline metrics for same demand
            base_cap = baseline_freq * config.train_capacity
            base_wait = round((60.0 / baseline_freq) / 2.0, 2)
            base_ratio = round(p_t / base_cap, 4) if base_cap > 0 else 0.0

            if chosen_k == min_freq and formula_k <= min_freq:
                reason = f"Low/moderate demand ({p_t:.0f} pax/h) satisfied at minimum service floor ({min_freq} trains/h)."
            elif chosen_k == max_freq and formula_k > max_freq:
                reason = f"High demand ({p_t:.0f} pax/h) requires {formula_k} trains/h; capped at {max_freq} trains/h by fleet/headway limit."
            else:
                reason = f"Balanced wait time vs operating cost for {p_t:.0f} pax/h (formula baseline: {formula_k} trains/h)."

            hourly_recommendations.append(
                {
                    "hour": h,
                    "time_slot": f"{h:02d}:00-{h:02d}:59",
                    "estimated_demand": p_t,
                    "formula_trains_per_hour": formula_k,
                    "recommended_trains_per_hour": chosen_k,
                    "recommended_headway_minutes": headway,
                    "estimated_waiting_time_minutes": avg_wait,
                    "estimated_load_ratio": load_ratio,
                    "fleet_trains_in_circulation": trains_needed,
                    "explanation": reason,
                }
            )

            base_waits.append(base_wait)
            opt_waits.append(avg_wait)
            base_loads.append(base_ratio)
            opt_loads.append(load_ratio)
            base_trains_total += baseline_freq
            opt_trains_total += chosen_k
            base_served += min(p_t, base_cap)
            opt_served += min(p_t, offered_cap)

        base_avg_wait = round(float(np.mean(base_waits)), 2)
        opt_avg_wait = round(float(np.mean(opt_waits)), 2)
        base_avg_load = round(float(np.mean(base_loads)), 4)
        opt_avg_load = round(float(np.mean(opt_loads)), 4)
        base_cost = round(base_trains_total * config.operating_cost_per_train, 2)
        opt_cost = round(opt_trains_total * config.operating_cost_per_train, 2)

        def _pct_improvement(base_val: float, opt_val: float, higher_is_better: bool = False) -> float:
            if base_val == 0:
                return 0.0
            diff = (opt_val - base_val) if higher_is_better else (base_val - opt_val)
            return round((diff / base_val) * 100.0, 2)

        comparison = {
            "baseline": {
                "avg_waiting_time_minutes": base_avg_wait,
                "avg_load_ratio": base_avg_load,
                "demand_served": round(base_served, 1),
                "total_train_trips": base_trains_total,
                "estimated_operating_cost": base_cost,
            },
            "optimized": {
                "avg_waiting_time_minutes": opt_avg_wait,
                "avg_load_ratio": opt_avg_load,
                "demand_served": round(opt_served, 1),
                "total_train_trips": opt_trains_total,
                "estimated_operating_cost": opt_cost,
            },
            "improvements_pct": {
                "waiting_time_reduction_pct": _pct_improvement(base_avg_wait, opt_avg_wait),
                "demand_served_change_pct": _pct_improvement(base_served, opt_served, higher_is_better=True),
                "operating_cost_change_pct": _pct_improvement(base_cost, opt_cost),
            },
        }

        run_id: int | None = None
        if persist:
            run = OptimizationRun(
                scenario_name=config.scenario_name,
                status="completed",
                objective_value=round(float(result.fun), 3),
                configuration={
                    "line_id": config.line_id,
                    "line_code": line.line_code,
                    "train_capacity": config.train_capacity,
                    "target_load_factor": config.target_load_factor,
                    "max_available_trains": config.max_available_trains,
                    "min_headway_minutes": config.min_headway_minutes,
                    "max_headway_minutes": config.max_headway_minutes,
                    "round_trip_minutes": round_trip,
                },
            )
            db.add(run)
            db.flush()
            for rec in hourly_recommendations:
                db.add(
                    OptimizationResult(
                        run_id=run.id,
                        line_id=config.line_id,
                        time_slot=rec["time_slot"],
                        recommended_trains_per_hour=rec["recommended_trains_per_hour"],
                        recommended_headway=rec["recommended_headway_minutes"],
                        estimated_waiting_time=rec["estimated_waiting_time_minutes"],
                        estimated_load_ratio=rec["estimated_load_ratio"],
                    )
                )
            db.commit()
            run_id = run.id

        return {
            "run_id": run_id,
            "label": self.PROTOTYPE_LABEL,
            "line_id": line.id,
            "line_code": line.line_code,
            "line_name": line.name,
            "constraints_applied": {
                "min_freq_per_hour": min_freq,
                "max_freq_per_hour": max_freq,
                "round_trip_minutes": round_trip,
                "max_available_trains": config.max_available_trains,
            },
            "objective_value": round(float(result.fun), 3),
            "hourly_recommendations": hourly_recommendations,
            "comparison": comparison,
        }
