"""Network topology and passenger route planning endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import get_network_payload, plan_metro_route

router = APIRouter(tags=["Network & Routing"])


@router.get("/network")
def get_network(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return full station coordinates, line sequences, and graph edges."""
    return get_network_payload(db)


@router.get("/routes")
def find_routes(
    source: int = Query(..., description="Origin station ID"),
    destination: int = Query(..., description="Destination station ID"),
    algorithm: str = Query(default="astar", pattern="^(astar|dijkstra)$"),
    w_travel: float = Query(default=1.0, ge=0.0),
    w_wait: float = Query(default=1.0, ge=0.0),
    w_interchange: float = Query(default=6.0, ge=0.0),
    w_distance: float = Query(default=0.2, ge=0.0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Compute recommended and alternative metro routes."""
    return plan_metro_route(
        db=db,
        source_id=source,
        destination_id=destination,
        algorithm=algorithm,
        w_travel=w_travel,
        w_wait=w_wait,
        w_interchange=w_interchange,
        w_distance=w_distance,
    )
