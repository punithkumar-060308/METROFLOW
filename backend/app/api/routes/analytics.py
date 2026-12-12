"""Analytics summary, scenario comparison, and provenance report endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import OptimizationResult, OptimizationRun
from app.services import get_analytics_summary, get_provenance_report

router = APIRouter(tags=["Analytics & Reports"])


@router.get("/analytics/summary")
def analytics_summary(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return admin dashboard KPI summary."""
    return get_analytics_summary(db)


@router.get("/analytics/comparison")
def compare_optimization_runs(
    run_id: int | None = Query(default=None, description="Optimization run ID (defaults to latest)"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return baseline vs optimized comparison metrics for a run."""
    query = db.query(OptimizationRun)
    run = (
        query.filter(OptimizationRun.id == run_id).first()
        if run_id is not None
        else query.order_by(OptimizationRun.created_at.desc()).first()
    )
    if run is None:
        return {"status": "no_runs", "comparison": None}

    results = (
        db.query(OptimizationResult)
        .filter(OptimizationResult.run_id == run.id)
        .order_by(OptimizationResult.time_slot)
        .all()
    )
    if not results:
        raise HTTPException(status_code=404, detail="No results for optimization run")

    avg_wait = sum(r.estimated_waiting_time for r in results) / len(results)
    avg_load = sum(r.estimated_load_ratio for r in results) / len(results)
    total_trains = sum(r.recommended_trains_per_hour for r in results)

    return {
        "run_id": run.id,
        "scenario_name": run.scenario_name,
        "configuration": run.configuration,
        "avg_waiting_time_minutes": round(avg_wait, 2),
        "avg_load_ratio": round(avg_load, 4),
        "total_train_trips": total_trains,
        "slots": [
            {
                "time_slot": r.time_slot,
                "trains_per_hour": r.recommended_trains_per_hour,
                "headway_minutes": r.recommended_headway,
                "waiting_time_minutes": r.estimated_waiting_time,
                "load_ratio": r.estimated_load_ratio,
            }
            for r in results
        ],
    }


@router.get("/reports/provenance")
def provenance_report(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return data source provenance and ML model evaluation metadata."""
    return get_provenance_report(db)
