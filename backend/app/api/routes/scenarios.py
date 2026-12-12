"""What-if Scenario Lab REST endpoints."""

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MetroLine, Scenario, ScenarioResult, User
from app.services.scenario_service import execute_scenario
from app.utils.security import require_admin

router = APIRouter(prefix="/scenarios", tags=["What-if Scenario Lab"])


class ScenarioCreateRequest(BaseModel):
    scenario_name: str = Field(min_length=3, max_length=150)
    line_id: int
    target_date: date | None = None
    time_period: str = Field(
        default="full_day",
        pattern="^(full_day|morning_peak|midday|evening_peak)$",
    )
    demand_source: str = Field(default="historical", pattern="^(historical|forecast)$")
    demand_multiplier: float = Field(default=1.0, ge=0.5, le=2.5)
    available_fleet: int = Field(default=24, ge=2, le=100)
    train_capacity: int = Field(default=1200, ge=300, le=3000)
    target_load_factor: float = Field(default=0.75, ge=0.3, le=1.1)
    min_headway: float = Field(default=4.0, ge=2.0, le=15.0)
    max_headway: float = Field(default=20.0, ge=5.0, le=60.0)


class ScenarioCompareRequest(BaseModel):
    scenario_ids: list[int] = Field(min_length=1, max_length=6)


def _serialize_scenario(s: Scenario, line_name: str | None = None) -> dict[str, Any]:
    return {
        "id": s.id,
        "scenario_name": s.scenario_name,
        "line_id": s.line_id,
        "line_name": line_name,
        "date": s.target_date.isoformat() if s.target_date else None,
        "time_period": s.time_period,
        "demand_source": s.demand_source,
        "demand_multiplier": s.demand_multiplier,
        "available_fleet": s.available_fleet,
        "train_capacity": s.train_capacity,
        "target_load_factor": s.target_load_factor,
        "min_headway": s.min_headway,
        "max_headway": s.max_headway,
        "status": s.status,
        "created_at": s.created_at.isoformat(),
    }


def _serialize_result(r: ScenarioResult) -> dict[str, Any]:
    return {
        "id": r.id,
        "scenario_id": r.scenario_id,
        "baseline_frequency": r.baseline_frequency,
        "optimized_frequency": r.optimized_frequency,
        "baseline_headway": r.baseline_headway,
        "optimized_headway": r.optimized_headway,
        "estimated_waiting_time": r.estimated_waiting_time,
        "estimated_load_ratio": r.estimated_load_ratio,
        "fleet_requirement": r.fleet_requirement,
        "feasibility_status": r.feasibility_status,
        "result_metadata": r.result_metadata,
        "created_at": r.created_at.isoformat(),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_scenario(
    payload: ScenarioCreateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict[str, Any]:
    """Save a new What-if scenario configuration (admin only)."""
    line = db.query(MetroLine).filter(MetroLine.id == payload.line_id).first()
    if not line:
        raise HTTPException(status_code=404, detail=f"Metro line {payload.line_id} not found")
    if payload.min_headway > payload.max_headway:
        raise HTTPException(status_code=400, detail="min_headway cannot exceed max_headway")

    scenario = Scenario(
        scenario_name=payload.scenario_name,
        line_id=payload.line_id,
        target_date=payload.target_date,
        time_period=payload.time_period,
        demand_source=payload.demand_source,
        demand_multiplier=payload.demand_multiplier,
        available_fleet=payload.available_fleet,
        train_capacity=payload.train_capacity,
        target_load_factor=payload.target_load_factor,
        min_headway=payload.min_headway,
        max_headway=payload.max_headway,
        status="draft",
        created_by=admin.id,
    )
    db.add(scenario)
    db.commit()
    db.refresh(scenario)
    return _serialize_scenario(scenario, line.name)


@router.get("")
def list_scenarios(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[dict[str, Any]]:
    """List all saved What-if scenarios ordered by most recent."""
    rows = (
        db.query(Scenario, MetroLine.name)
        .join(MetroLine, Scenario.line_id == MetroLine.id)
        .order_by(Scenario.id.desc())
        .all()
    )
    return [_serialize_scenario(s, lname) for s, lname in rows]


@router.get("/{scenario_id}")
def get_scenario(
    scenario_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, Any]:
    """Get scenario configuration and its latest result."""
    scenario = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")
    line = db.query(MetroLine).filter(MetroLine.id == scenario.line_id).first()
    latest_res = (
        db.query(ScenarioResult)
        .filter(ScenarioResult.scenario_id == scenario_id)
        .order_by(ScenarioResult.id.desc())
        .first()
    )
    return {
        "scenario": _serialize_scenario(scenario, line.name if line else None),
        "latest_result": _serialize_result(latest_res) if latest_res else None,
    }


@router.post("/{scenario_id}/run")
def run_scenario_endpoint(
    scenario_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, Any]:
    """Execute optimization for a saved scenario (admin only)."""
    scenario = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")
    line = db.query(MetroLine).filter(MetroLine.id == scenario.line_id).first()
    result = execute_scenario(db, scenario)
    return {
        "scenario": _serialize_scenario(scenario, line.name if line else None),
        "result": _serialize_result(result),
    }


@router.get("/{scenario_id}/results")
def get_scenario_results(
    scenario_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[dict[str, Any]]:
    """Return execution results for a scenario."""
    results = (
        db.query(ScenarioResult)
        .filter(ScenarioResult.scenario_id == scenario_id)
        .order_by(ScenarioResult.id.desc())
        .all()
    )
    return [_serialize_result(r) for r in results]


@router.post("/compare")
def compare_scenarios(
    payload: ScenarioCompareRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, Any]:
    """Compare multiple executed scenarios side by side."""
    comparisons: list[dict[str, Any]] = []
    for sid in payload.scenario_ids:
        scenario = db.query(Scenario).filter(Scenario.id == sid).first()
        if not scenario:
            continue
        res = (
            db.query(ScenarioResult)
            .filter(ScenarioResult.scenario_id == sid)
            .order_by(ScenarioResult.id.desc())
            .first()
        )
        if not res:
            continue
        comparisons.append(
            {
                "scenario_id": scenario.id,
                "scenario_name": scenario.scenario_name,
                "demand_multiplier": scenario.demand_multiplier,
                "available_fleet": scenario.available_fleet,
                "baseline_frequency": res.baseline_frequency,
                "optimized_frequency": res.optimized_frequency,
                "baseline_headway": res.baseline_headway,
                "optimized_headway": res.optimized_headway,
                "estimated_waiting_time": res.estimated_waiting_time,
                "estimated_load_ratio": res.estimated_load_ratio,
                "fleet_requirement": res.fleet_requirement,
                "feasibility_status": res.feasibility_status,
                "operating_cost": "Unavailable",
            }
        )
    return {"scenarios": comparisons}


@router.delete("/{scenario_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scenario(
    scenario_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> None:
    """Delete a saved scenario (admin only)."""
    scenario = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")
    db.delete(scenario)
    db.commit()
