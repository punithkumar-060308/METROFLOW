"""Train frequency and schedule optimization endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import OptimizationResult, OptimizationRun
from app.schemas import OptimizationRunRequest, OptimizationRunSummary
from app.services import run_optimization_pipeline

router = APIRouter(prefix="/optimization", tags=["Optimization"])


@router.post("/run")
def run_optimization(
    payload: OptimizationRunRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Run frequency and optional slot-schedule optimization and persist results."""
    return run_optimization_pipeline(
        db=db,
        line_id=payload.line_id,
        scenario_name=payload.scenario_name,
        train_capacity=payload.train_capacity,
        target_load_factor=payload.target_load_factor,
        max_available_trains=payload.max_available_trains,
        min_headway_minutes=payload.min_headway_minutes,
        max_headway_minutes=payload.max_headway_minutes,
        include_slot_schedule=payload.include_slot_schedule,
        slot_duration_minutes=payload.slot_duration_minutes,
    )


@router.get("", response_model=list[OptimizationRunSummary])
def list_optimization_runs(db: Session = Depends(get_db)) -> list[OptimizationRun]:
    """List saved optimization runs ordered by most recent."""
    return db.query(OptimizationRun).order_by(OptimizationRun.created_at.desc()).all()


@router.get("/{run_id}")
def get_optimization_run(run_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return a specific optimization run and its hourly recommendations."""
    run = db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()
    if run is None:
        raise HTTPException(status_code=404, detail=f"Optimization run {run_id} not found")

    results = (
        db.query(OptimizationResult)
        .filter(OptimizationResult.run_id == run_id)
        .order_by(OptimizationResult.time_slot)
        .all()
    )
    return {
        "id": run.id,
        "scenario_name": run.scenario_name,
        "status": run.status,
        "objective_value": run.objective_value,
        "configuration": run.configuration,
        "created_at": run.created_at.isoformat(),
        "results": [
            {
                "id": r.id,
                "line_id": r.line_id,
                "time_slot": r.time_slot,
                "recommended_trains_per_hour": r.recommended_trains_per_hour,
                "recommended_headway": r.recommended_headway,
                "estimated_waiting_time": r.estimated_waiting_time,
                "estimated_load_ratio": r.estimated_load_ratio,
            }
            for r in results
        ],
    }
