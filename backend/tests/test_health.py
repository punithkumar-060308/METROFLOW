"""Phase 1 smoke tests for the FastAPI application skeleton."""

import asyncio
import httpx

from app.main import app


async def _get(path: str) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.get(path)


def test_root_endpoint() -> None:
    """Verify root endpoint responds with service metadata."""
    response = asyncio.run(_get("/"))
    assert response.status_code == 200
    payload = response.json()
    assert payload["message"] == "METROFLOW backend is running"
    assert payload["docs_url"] == "/docs"
    assert payload["health_url"] == "/api/health"


def test_health_endpoint() -> None:
    """Verify /api/health returns ok status."""
    response = asyncio.run(_get("/api/health"))
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "METROFLOW"
