"""Live Metro Operations Simulator REST & WebSocket endpoints."""

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.simulator import TrainSimulationEngine
from app.database import SessionLocal, get_db
from app.models import SimulatedTrain, SimulationEvent, User
from app.utils.security import require_admin

router = APIRouter(prefix="/simulator", tags=["Operations Simulator"])
engine = TrainSimulationEngine()


class StartSimulationRequest(BaseModel):
    session_name: str = Field(default="Namma Metro Operations Simulation", min_length=3, max_length=150)
    simulation_speed: float = Field(default=2.0, ge=0.5, le=20.0)
    trains_per_line: int = Field(default=4, ge=2, le=10)


class DelayRequest(BaseModel):
    train_id: int
    delay_minutes: float = Field(default=5.0, ge=1.0, le=60.0)


class DisruptionRequest(BaseModel):
    station_id: int
    reason: str = Field(default="Simulated station stoppage", min_length=3, max_length=200)


@router.post("/start")
def start_simulation(
    payload: StartSimulationRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict[str, Any]:
    """Start a new simulated metro operations session (admin only)."""
    session = engine.start_session(
        db,
        session_name=payload.session_name,
        simulation_speed=payload.simulation_speed,
        trains_per_line=payload.trains_per_line,
        created_by=admin.id,
    )
    return engine.build_state_payload(db, session)


@router.post("/pause")
def pause_simulation(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, Any]:
    """Pause the active simulation session (admin only)."""
    session = engine.get_latest_session(db)
    if not session:
        raise HTTPException(status_code=404, detail="No simulation session found")
    updated = engine.set_status(db, session.id, "paused")
    return engine.build_state_payload(db, updated)


@router.post("/resume")
def resume_simulation(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, Any]:
    """Resume a paused simulation session (admin only)."""
    session = engine.get_latest_session(db)
    if not session:
        raise HTTPException(status_code=404, detail="No simulation session found")
    updated = engine.set_status(db, session.id, "running")
    return engine.build_state_payload(db, updated)


@router.post("/reset")
def reset_simulation(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict[str, Any]:
    """Reset simulation with a fresh session (admin only)."""
    prev = engine.get_latest_session(db)
    speed = prev.simulation_speed if prev else 2.0
    session = engine.start_session(
        db,
        session_name="Reset Namma Metro Simulation",
        simulation_speed=speed,
        created_by=admin.id,
    )
    return engine.build_state_payload(db, session)


@router.get("/status")
def get_simulation_status(
    advance: bool = True,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, Any]:
    """Return current simulation state, optionally advancing one tick."""
    session = engine.get_latest_session(db)
    if not session:
        return {"status": "idle", "trains": [], "events": [], "kpis": {"active_trains": 0, "running_trains": 0, "delayed_trains": 0, "disrupted_services": 0}}
    if advance and session.status == "running":
        return engine.step(db, session.id, elapsed_seconds=2.0)
    return engine.build_state_payload(db, session)


@router.get("/trains")
def list_simulated_trains(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[dict[str, Any]]:
    """List all trains in the latest simulation session."""
    session = engine.get_latest_session(db)
    if not session:
        return []
    return engine.build_state_payload(db, session)["trains"]


@router.get("/trains/{train_id}")
def get_simulated_train(
    train_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, Any]:
    """Return details for a specific simulated train."""
    train = db.query(SimulatedTrain).filter(SimulatedTrain.id == train_id).first()
    if not train:
        raise HTTPException(status_code=404, detail=f"Train {train_id} not found")
    session = engine.get_latest_session(db)
    if not session:
        raise HTTPException(status_code=404, detail="No simulation session found")
    trains = engine.build_state_payload(db, session)["trains"]
    match = next((t for t in trains if t["id"] == train_id), None)
    if not match:
        raise HTTPException(status_code=404, detail=f"Train {train_id} not in active session")
    return match


@router.post("/delay")
def trigger_delay(
    payload: DelayRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, Any]:
    """Apply a simulated delay to a train (admin only)."""
    session = engine.get_latest_session(db)
    if not session:
        raise HTTPException(status_code=404, detail="No simulation session found")
    res = engine.apply_delay(db, session.id, payload.train_id, payload.delay_minutes)
    return {"effect": res, "state": engine.build_state_payload(db, session)}


@router.post("/disruption")
def trigger_disruption(
    payload: DisruptionRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, Any]:
    """Simulate a station disruption/stoppage (admin only)."""
    session = engine.get_latest_session(db)
    if not session:
        raise HTTPException(status_code=404, detail="No simulation session found")
    res = engine.apply_disruption(db, session.id, payload.station_id, payload.reason)
    return {"effect": res, "state": engine.build_state_payload(db, session)}


@router.get("/events")
def list_simulation_events(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[dict[str, Any]]:
    """Return recent simulation events."""
    session = engine.get_latest_session(db)
    if not session:
        return []
    events = (
        db.query(SimulationEvent)
        .filter(SimulationEvent.session_id == session.id)
        .order_by(SimulationEvent.id.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": e.id,
            "event_type": e.event_type,
            "description": e.description,
            "event_timestamp": e.event_timestamp.isoformat(),
            "train_id": e.train_id,
            "station_id": e.station_id,
        }
        for e in events
    ]


@router.websocket("/ws")
async def simulation_websocket(websocket: WebSocket) -> None:
    """Stream live simulation ticks every 1.5 seconds over WebSocket."""
    await websocket.accept()
    try:
        while True:
            with SessionLocal() as db:
                session = engine.get_latest_session(db)
                if session is not None:
                    payload = engine.step(db, session.id, elapsed_seconds=1.5)
                    await websocket.send_json(payload)
            await asyncio.sleep(1.5)
    except WebSocketDisconnect:
        return
