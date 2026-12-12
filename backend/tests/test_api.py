"""End-to-end API integration tests for Phase 9."""

import asyncio
import uuid

import httpx

from app.main import app


async def _request(method: str, path: str, **kwargs) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, **kwargs)


def test_stations_lines_and_network_endpoints() -> None:
    stations_res = asyncio.run(_request("GET", "/api/stations"))
    assert stations_res.status_code == 200
    stations = stations_res.json()
    assert len(stations) == 88

    lines_res = asyncio.run(_request("GET", "/api/lines"))
    assert lines_res.status_code == 200
    lines = lines_res.json()
    assert len(lines) == 4

    network_res = asyncio.run(_request("GET", "/api/network"))
    assert network_res.status_code == 200
    net = network_res.json()
    assert len(net["stations"]) == 88
    assert len(net["edges"]) == 174


def test_routes_endpoint_returns_recommended_path() -> None:
    stations = asyncio.run(_request("GET", "/api/stations")).json()
    by_code = {s["station_code"]: s["id"] for s in stations}
    src = by_code["IDN"]
    dst = by_code["JYN"]

    res = asyncio.run(_request("GET", f"/api/routes?source={src}&destination={dst}&algorithm=astar"))
    assert res.status_code == 200
    data = res.json()
    assert data["recommended"]["interchange_count"] == 1
    assert len(data["recommended"]["steps"]) > 1


def test_demand_predictions_congestion_and_analytics_endpoints() -> None:
    stations = asyncio.run(_request("GET", "/api/stations")).json()
    kgwa_id = next(s["id"] for s in stations if s["station_code"] == "KGWA")

    demand_res = asyncio.run(_request("GET", f"/api/demand/station/{kgwa_id}"))
    assert demand_res.status_code == 200
    assert demand_res.json()["summary"]["unique_stations"] == 1

    pred_overview = asyncio.run(_request("GET", "/api/predictions"))
    assert pred_overview.status_code == 200
    assert pred_overview.json()["status"] == "ready"

    pred_stn = asyncio.run(_request("GET", f"/api/predictions/station/{kgwa_id}?horizon_hours=12"))
    assert pred_stn.status_code == 200
    assert len(pred_stn.json()["forecasts"]) == 12

    cong_res = asyncio.run(_request("GET", "/api/congestion"))
    assert cong_res.status_code == 200
    assert len(cong_res.json()["station_congestion"]) > 0

    summary_res = asyncio.run(_request("GET", "/api/analytics/summary"))
    assert summary_res.status_code == 200
    assert summary_res.json()["total_stations"] == 88

    prov_res = asyncio.run(_request("GET", "/api/reports/provenance"))
    assert prov_res.status_code == 200
    assert len(prov_res.json()["data_sources"]) >= 4


def test_optimization_run_and_auth_endpoints() -> None:
    lines = asyncio.run(_request("GET", "/api/lines")).json()
    purple_id = next(l["id"] for l in lines if l["line_code"] == "PURPLE")

    opt_res = asyncio.run(
        _request(
            "POST",
            "/api/optimization/run",
            json={
                "line_id": purple_id,
                "scenario_name": "API Integration Test Run",
                "train_capacity": 1200,
                "target_load_factor": 0.75,
                "max_available_trains": 20,
                "min_headway_minutes": 4.0,
                "max_headway_minutes": 20.0,
                "include_slot_schedule": True,
                "slot_duration_minutes": 5,
            },
        )
    )
    assert opt_res.status_code == 200
    payload = opt_res.json()
    assert payload["run_id"] is not None
    assert payload["schedule"]["status"] == "completed"

    run_detail = asyncio.run(_request("GET", f"/api/optimization/{payload['run_id']}"))
    assert run_detail.status_code == 200
    assert len(run_detail.json()["results"]) == 19

    # Auth register + login + /me
    uname = f"user_{uuid.uuid4().hex[:8]}"
    reg_res = asyncio.run(
        _request(
            "POST",
            "/api/auth/register",
            json={
                "username": uname,
                "email": f"{uname}@example.com",
                "password": "secret_password_123",
                "role": "passenger",
            },
        )
    )
    assert reg_res.status_code == 201
    token = reg_res.json()["access_token"]

    me_res = asyncio.run(
        _request("GET", "/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    )
    assert me_res.status_code == 200
    assert me_res.json()["username"] == uname
