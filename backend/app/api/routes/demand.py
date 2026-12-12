"""Passenger demand analytics endpoints."""

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import get_demand_analytics

router = APIRouter(prefix="/demand", tags=["Demand Analytics"])


@router.get("")
def get_network_demand(
    station_id: int | None = Query(default=None),
    line_id: int | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    day_type: str = Query(default="all", pattern="^(all|weekday|weekend)$"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return hourly, daily, station-wise, and corridor demand analytics."""
    return get_demand_analytics(
        db=db,
        station_id=station_id,
        line_id=line_id,
        start_date=start_date,
        end_date=end_date,
        day_type=day_type,
    )


@router.get("/station/{station_id}")
def get_station_demand(
    station_id: int,
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    day_type: str = Query(default="all", pattern="^(all|weekday|weekend)$"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return demand analytics for a specific station."""
    return get_demand_analytics(
        db=db,
        station_id=station_id,
        start_date=start_date,
        end_date=end_date,
        day_type=day_type,
    )
