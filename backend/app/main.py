"""FastAPI application entrypoint for METROFLOW."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.config import get_settings
from app.utils.exceptions import (
    InvalidRouteError,
    InvalidStationError,
    MetroflowError,
    MissingDatasetError,
    OptimizationFailureError,
    PredictionFailureError,
)


def create_application() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=f"{settings.app_name} API",
        description=(
            "Intelligent Metro Network Analysis and Public Transport Optimization "
            "System for Bengaluru Namma Metro (BMRCL)."
        ),
        version="1.0.0",
        debug=settings.debug,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(InvalidStationError)
    async def handle_invalid_station(_: Request, exc: InvalidStationError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @application.exception_handler(InvalidRouteError)
    async def handle_invalid_route(_: Request, exc: InvalidRouteError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @application.exception_handler(MissingDatasetError)
    async def handle_missing_dataset(_: Request, exc: MissingDatasetError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": str(exc)})

    @application.exception_handler(OptimizationFailureError)
    async def handle_optimization_error(_: Request, exc: OptimizationFailureError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @application.exception_handler(PredictionFailureError)
    async def handle_prediction_error(_: Request, exc: PredictionFailureError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @application.exception_handler(MetroflowError)
    async def handle_domain_error(_: Request, exc: MetroflowError) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detail": str(exc)})

    application.include_router(api_router, prefix=settings.api_v1_prefix)

    @application.get("/", tags=["System"])
    async def root() -> dict[str, str]:
        """Root endpoint confirming the API server is running."""
        return {
            "message": f"{settings.app_name} backend is running",
            "docs_url": "/docs",
            "health_url": f"{settings.api_v1_prefix}/health",
        }

    return application


app = create_application()
