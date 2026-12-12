"""Service layer orchestrating repositories and core domain engines."""

from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.core.congestion import CongestionAnalyzer, CongestionConfig
from app.core.demand_engine import DemandAnalysisEngine, DemandFilter
from app.core.frequency_optimizer import FrequencyOptimizationConfig, FrequencyOptimizer
from app.core.graph import MetroGraph
from app.core.network import MetroNetwork
from app.core.routing import (
    AStarRoutingStrategy,
    DijkstraRoutingStrategy,
    RouteCriteriaWeights,
    RoutePlanner,
)
from app.core.schedule_optimizer import ScheduleConfig, ScheduleOptimizer
from app.models import DataSource, LineStation, MetroLine, OptimizationResult, OptimizationRun, Ridership, Station
from app.utils.exceptions import InvalidStationError
from app.utils.file_io import read_json
from ml.predict import DemandPredictor
from ml.preprocessing import load_ridership_history

SAVED_MODELS_DIR = Path("ml/saved_models")


def get_network_payload(db: Session) -> dict[str, Any]:
    """Return full metro network graph payload for map and topology views."""
    network = MetroNetwork.from_db(db)
    line_station_rows = (
        db.query(LineStation.line_id, LineStation.station_id, LineStation.sequence_number)
        .order_by(LineStation.line_id, LineStation.sequence_number)
        .all()
    )
    line_sequences: dict[int, list[int]] = {}
    for lid, sid, _ in line_station_rows:
        line_sequences.setdefault(lid, []).append(sid)

    return {
        "lines": [
            {
                "id": line.id,
                "line_code": line.line_code,
                "name": line.name,
                "color": line.color,
                "station_ids": line_sequences.get(line.id, []),
            }
            for line in network.lines.values()
        ],
        "stations": [
            {
                "id": s.id,
                "station_code": s.station_code,
                "name": s.name,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "is_interchange": s.is_interchange,
                "has_rti_code": s.has_rti_code,
            }
            for s in sorted(network.stations.values(), key=lambda x: x.name)
        ],
        "edges": [
            {
                "from_station_id": e.from_station_id,
                "to_station_id": e.to_station_id,
                "line_id": e.line_id,
                "line_code": e.line_code,
                "distance_km": e.distance_km,
                "travel_time_minutes": e.travel_time_minutes,
            }
            for e in network.edges
        ],
    }


def plan_metro_route(
    db: Session,
    source_id: int,
    destination_id: int,
    algorithm: str = "astar",
    w_travel: float = 1.0,
    w_wait: float = 1.0,
    w_interchange: float = 6.0,
    w_distance: float = 0.2,
) -> dict[str, Any]:
    """Compute recommended and alternative routes between two stations."""
    network = MetroNetwork.from_db(db)
    graph = MetroGraph(network)
    strategy = (
        DijkstraRoutingStrategy() if algorithm.lower() == "dijkstra" else AStarRoutingStrategy()
    )
    planner = RoutePlanner(graph, strategy=strategy)
    weights = RouteCriteriaWeights(
        w1_travel_time=w_travel,
        w2_waiting_time=w_wait,
        w3_interchange_penalty=w_interchange,
        w4_distance=w_distance,
    )
    result = planner.plan_with_alternatives(source_id, destination_id, weights)

    def _serialize_route(r: Any) -> dict[str, Any]:
        return {
            "algorithm": r.algorithm,
            "source_station_id": r.source_station_id,
            "destination_station_id": r.destination_station_id,
            "station_ids": r.station_ids,
            "station_names": r.station_names,
            "total_travel_time_minutes": r.total_travel_time_minutes,
            "total_waiting_time_minutes": r.total_waiting_time_minutes,
            "total_distance_km": r.total_distance_km,
            "interchange_count": r.interchange_count,
            "total_cost": r.total_cost,
            "steps": [
                {
                    "from_station_id": s.from_station_id,
                    "from_station_name": s.from_station_name,
                    "to_station_id": s.to_station_id,
                    "to_station_name": s.to_station_name,
                    "line_id": s.line_id,
                    "line_code": s.line_code,
                    "travel_time_minutes": s.travel_time_minutes,
                    "distance_km": s.distance_km,
                    "is_transfer": s.is_transfer,
                }
                for s in r.steps
            ],
        }

    return {
        "recommended": _serialize_route(result["recommended"]),
        "alternatives": [_serialize_route(alt) for alt in result["alternatives"]],
    }


def get_demand_analytics(
    db: Session,
    station_id: int | None = None,
    line_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    day_type: str = "all",
) -> dict[str, Any]:
    """Return demand analytics summary, hourly/daily profiles, rankings, and corridors."""
    engine = DemandAnalysisEngine.from_db(
        db,
        DemandFilter(
            station_id=station_id,
            line_id=line_id,
            start_date=start_date,
            end_date=end_date,
            day_type=day_type,
        ),
    )
    return {
        "summary": engine.summary_stats(),
        "hourly_profile": engine.hourly_profile(),
        "daily_demand": engine.daily_demand(),
        "station_ranking": engine.station_ranking(limit=20),
        "weekday_vs_weekend": engine.weekday_vs_weekend(),
        "corridor_demand": engine.corridor_demand(db),
    }


def get_station_predictions(
    db: Session,
    station_id: int,
    horizon_hours: int = 24,
) -> dict[str, Any]:
    """Forecast hourly demand for a station using the trained ML model."""
    station = db.query(Station).filter(Station.id == station_id).first()
    if station is None:
        raise InvalidStationError(f"Station ID {station_id} not found")

    predictor = DemandPredictor.from_saved_dir(SAVED_MODELS_DIR)
    hist_df = load_ridership_history(db=db)
    station_hist = hist_df[hist_df["station_id"] == station_id].tail(48)

    if station_hist.empty:
        return {
            "station_id": station.id,
            "station_name": station.name,
            "station_code": station.station_code,
            "model_metadata": predictor.metadata,
            "forecasts": [],
            "note": "No historical RTI ridership available for this station (e.g., GTFS-only/upcoming corridor).",
        }

    forecasts = predictor.predict_station_horizon(
        station_id=station_id,
        recent_history=station_hist,
        horizon_hours=horizon_hours,
    )
    recent_actuals = [
        {
            "timestamp": row.timestamp.isoformat(),
            "entries": int(row.entries),
            "exits": int(row.exits),
        }
        for row in station_hist.tail(24).itertuples(index=False)
    ]
    return {
        "station_id": station.id,
        "station_name": station.name,
        "station_code": station.station_code,
        "model_metadata": predictor.metadata,
        "recent_actuals": recent_actuals,
        "forecasts": forecasts,
    }


def get_congestion_report(
    db: Session,
    target_hour: int | None = None,
    train_capacity: int = 1200,
) -> dict[str, Any]:
    """Run CongestionAnalyzer with configured capacity."""
    analyzer = CongestionAnalyzer(CongestionConfig(train_capacity=train_capacity))
    return analyzer.analyze(db, target_hour=target_hour)


def run_optimization_pipeline(
    db: Session,
    *,
    line_id: int,
    scenario_name: str,
    train_capacity: int,
    target_load_factor: float,
    max_available_trains: int,
    min_headway_minutes: float,
    max_headway_minutes: float,
    include_slot_schedule: bool,
    slot_duration_minutes: int,
) -> dict[str, Any]:
    """Execute FrequencyOptimizer and optionally ScheduleOptimizer."""
    freq_cfg = FrequencyOptimizationConfig(
        line_id=line_id,
        scenario_name=scenario_name,
        train_capacity=train_capacity,
        target_load_factor=target_load_factor,
        max_available_trains=max_available_trains,
        min_headway_minutes=min_headway_minutes,
        max_headway_minutes=max_headway_minutes,
    )
    freq_res = FrequencyOptimizer().optimize(db, freq_cfg, persist=True)

    schedule_res = None
    if include_slot_schedule:
        hourly_targets = {
            rec["hour"]: rec["recommended_trains_per_hour"]
            for rec in freq_res["hourly_recommendations"]
        }
        sched_cfg = ScheduleConfig(
            slot_duration_minutes=slot_duration_minutes,
            min_headway_minutes=max(slot_duration_minutes, int(round(min_headway_minutes))),
            max_headway_minutes=int(round(max_headway_minutes)),
            max_available_trains=max_available_trains,
            round_trip_minutes=int(round(freq_res["constraints_applied"]["round_trip_minutes"])),
        )
        schedule_res = ScheduleOptimizer().optimize(hourly_targets, sched_cfg)

    freq_res["schedule"] = schedule_res
    return freq_res


def get_analytics_summary(db: Session) -> dict[str, Any]:
    """Return high-level Admin KPIs across network, ridership, and optimization."""
    demand = DemandAnalysisEngine.from_db(db)
    stats = demand.summary_stats()
    top_stations = demand.station_ranking(limit=5)
    latest_runs = (
        db.query(OptimizationRun)
        .order_by(OptimizationRun.created_at.desc())
        .limit(5)
        .all()
    )
    return {
        "total_stations": db.query(Station).count(),
        "total_lines": db.query(MetroLine).count(),
        "total_ridership_records": db.query(Ridership).count(),
        "demand_summary": stats,
        "high_demand_stations": top_stations,
        "latest_optimization_runs": [
            {
                "id": r.id,
                "scenario_name": r.scenario_name,
                "status": r.status,
                "objective_value": r.objective_value,
                "created_at": r.created_at.isoformat(),
            }
            for r in latest_runs
        ],
    }


def get_provenance_report(db: Session) -> dict[str, Any]:
    """Return data sources and ML evaluation metadata for Reports page."""
    sources = db.query(DataSource).all()
    model_meta = None
    meta_path = SAVED_MODELS_DIR / "model_metadata.json"
    if meta_path.exists():
        model_meta = read_json(meta_path)

    return {
        "data_sources": [
            {
                "id": s.id,
                "source_name": s.source_name,
                "source_url": s.source_url,
                "license": s.license,
                "file_name": s.file_name,
                "checksum": s.checksum,
                "description": s.description,
                "retrieved_at": s.retrieved_at.isoformat(),
            }
            for s in sources
        ],
        "model_evaluation": model_meta,
    }
