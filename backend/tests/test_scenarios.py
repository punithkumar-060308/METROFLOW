"""Automated tests for Feature 2: What-if Scenario Lab."""

import asyncio
import uuid

import httpx

from app.main import app


async def _request(method: str, path: str, **kwargs) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, **kwargs)


def _register_token(role: str) -> str:
    uname = f"scen_{role}_{uuid.uuid4().hex[:6]}"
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


def test_scenario_lab_crud_run_compare_and_rbac() -> None:
    passenger_token = _register_token("passenger")
    admin_token = _register_token("admin")

    lines = asyncio.run(_request("GET", "/api/lines")).json()
    purple_id = next(l["id"] for l in lines if l["line_code"] == "PURPLE")

    # Passenger rejected
    unauth = asyncio.run(
        _request(
            "POST",
            "/api/scenarios",
            json={"scenario_name": "Denied", "line_id": purple_id},
            headers={"Authorization": f"Bearer {passenger_token}"},
        )
    )
    assert unauth.status_code == 403

    headers = {"Authorization": f"Bearer {admin_token}"}

    # Invalid headway rejected
    bad = asyncio.run(
        _request(
            "POST",
            "/api/scenarios",
            json={
                "scenario_name": "Bad Headway",
                "line_id": purple_id,
                "min_headway": 15.0,
                "max_headway": 5.0,
            },
            headers=headers,
        )
    )
    assert bad.status_code == 400

    # Scenario A: Normal 1.0x demand
    s1 = asyncio.run(
        _request(
            "POST",
            "/api/scenarios",
            json={
                "scenario_name": "Baseline Demand 1.0x",
                "line_id": purple_id,
                "time_period": "morning_peak",
                "demand_source": "historical",
                "demand_multiplier": 1.0,
                "available_fleet": 24,
                "train_capacity": 1200,
                "target_load_factor": 0.75,
                "min_headway": 4.0,
                "max_headway": 15.0,
            },
            headers=headers,
        )
    )
    assert s1.status_code == 201
    s1_id = s1.json()["id"]

    r1 = asyncio.run(_request("POST", f"/api/scenarios/{s1_id}/run", headers=headers))
    assert r1.status_code == 200
    assert r1.json()["result"]["result_metadata"]["operating_cost"] is None

    # Scenario B: High 1.5x demand with tight fleet -> higher load / warning
    s2 = asyncio.run(
        _request(
            "POST",
            "/api/scenarios",
            json={
                "scenario_name": "Surge Demand 1.5x",
                "line_id": purple_id,
                "time_period": "morning_peak",
                "demand_source": "forecast",
                "demand_multiplier": 1.5,
                "available_fleet": 6,
                "train_capacity": 900,
                "target_load_factor": 0.75,
                "min_headway": 5.0,
                "max_headway": 20.0,
            },
            headers=headers,
        )
    )
    assert s2.status_code == 201
    s2_id = s2.json()["id"]

    r2 = asyncio.run(_request("POST", f"/api/scenarios/{s2_id}/run", headers=headers))
    assert r2.status_code == 200
    assert r2.json()["result"]["estimated_load_ratio"] > 0

    # Compare A and B
    cmp_res = asyncio.run(
        _request(
            "POST",
            "/api/scenarios/compare",
            json={"scenario_ids": [s1_id, s2_id]},
            headers=headers,
        )
    )
    assert cmp_res.status_code == 200
    assert len(cmp_res.json()["scenarios"]) == 2

    # Delete Scenario B
    del_res = asyncio.run(_request("DELETE", f"/api/scenarios/{s2_id}", headers=headers))
    assert del_res.status_code == 204
