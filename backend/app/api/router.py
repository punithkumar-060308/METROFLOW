"""Root API router for METROFLOW."""

from fastapi import APIRouter

from app.api.routes import (
    analytics,
    auth,
    congestion,
    demand,
    lines,
    optimization,
    predictions,
    routes,
    scenarios,
    simulator,
    stations,
)
from app.config import get_settings

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(stations.router)
api_router.include_router(lines.router)
api_router.include_router(routes.router)
api_router.include_router(demand.router)
api_router.include_router(predictions.router)
api_router.include_router(congestion.router)
api_router.include_router(optimization.router)
api_router.include_router(analytics.router)
api_router.include_router(simulator.router)
api_router.include_router(scenarios.router)


@api_router.get("/health", tags=["System"])
async def health_check() -> dict[str, str]:
    """Return service health and operational status."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
        "phase": "Operational API",
    }
