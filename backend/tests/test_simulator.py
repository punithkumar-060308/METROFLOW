"""Automated tests for Feature 1: Live Metro Operations Simulator."""

import asyncio
import uuid

import httpx
import pytest

from app.core.simulator import TrainSimulationEngine
from app.database import SessionLocal
from app.main import app
from app.models import Station
from app.utils.exceptions import InvalidStationError


async def _request(method: str, path: str, **kwargs) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, **kwargs)


def _register_token(role: str) -> str:
    uname = f"sim_{role}_{uuid.uuid4().hex[:6]}"
    res = asyncio.run(
        _request(
            "POST",
            "/api/auth/register",
            json={
                "username": uname,
                "email": f"{uname}@example.com",
                "password": "password123",
                "role": role,
            },
        )
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def test_simulation_engine_movement_delay_and_disruption() -> None:
    eng = TrainSimulationEngine()
    with SessionLocal() as db:
        session = eng.start_session(db, session_name="Unit Test Sim", simulation_speed=5.0, trains_per_line=2)
        assert session.status == "running"

        initial = eng.build_state_payload(db, session)
        assert initial["kpis"]["active_trains"] >= 6
        first_train = initial["trains"][0]
        init_prog = first_train["progress"]

        # Step forward -> train moves
        after_step = eng.step(db, session.id, elapsed_seconds=10.0)
        moved_train = next(t for t in after_step["trains"] if t["id"] == first_train["id"])
        assert moved_train["progress"] != init_prog or moved_train["current_station_id"] != first_train["current_station_id"]

        # Pause & Resume
        eng.set_status(db, session.id, "paused")
        paused_state = eng.step(db, session.id, elapsed_seconds=10.0)
        assert paused_state["session"]["status"] == "paused"

        eng.set_status(db, session.id, "running")
        resumed = eng.step(db, session.id, elapsed_seconds=2.0)
        assert resumed["session"]["status"] == "running"

        # Delay handling
        delay_res = eng.apply_delay(db, session.id, first_train["id"], 5.0)
        assert delay_res["delay_minutes"] == 5.0

        # Disruption handling & invalid station
        kgwa = db.query(Station).filter_by(station_code="KGWA").first()
        assert kgwa is not None
        disrupt = eng.apply_disruption(db, session.id, kgwa.id, "Test stoppage")
        assert disrupt["station_name"] == kgwa.name

        with pytest.raises(InvalidStationError):
            eng.apply_disruption(db, session.id, 999999, "Invalid")


def test_simulator_api_requires_admin_and_works_end_to_end() -> None:
    passenger_token = _register_token("passenger")
    admin_token = _register_token("admin")

    # Passenger cannot start simulation
    unauth = asyncio.run(
        _request(
            "POST",
            "/api/simulator/start",
            json={"session_name": "Unauthorized"},
            headers={"Authorization": f"Bearer {passenger_token}"},
        )
    )
    assert unauth.status_code == 403

    headers = {"Authorization": f"Bearer {admin_token}"}
    start_res = asyncio.run(
        _request(
            "POST",
            "/api/simulator/start",
            json={"session_name": "API Sim Test", "simulation_speed": 3.0, "trains_per_line": 2},
            headers=headers,
        )
    )
    assert start_res.status_code == 200
    trains = start_res.json()["trains"]
    assert len(trains) >= 6

    status_res = asyncio.run(_request("GET", "/api/simulator/status?advance=true", headers=headers))
    assert status_res.status_code == 200
    assert status_res.json()["kpis"]["active_trains"] == len(trains)

    pause_res = asyncio.run(_request("POST", "/api/simulator/pause", headers=headers))
    assert pause_res.status_code == 200
    assert pause_res.json()["session"]["status"] == "paused"

    resume_res = asyncio.run(_request("POST", "/api/simulator/resume", headers=headers))
    assert resume_res.status_code == 200
    assert resume_res.json()["session"]["status"] == "running"

    reset_res = asyncio.run(_request("POST", "/api/simulator/reset", headers=headers))
    assert reset_res.status_code == 200
