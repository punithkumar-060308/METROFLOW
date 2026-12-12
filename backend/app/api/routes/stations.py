"""Station endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import LineStation, MetroLine, Station
from app.schemas import StationOut

router = APIRouter(prefix="/stations", tags=["Stations"])


@router.get("", response_model=list[StationOut])
def list_stations(
    search: str | None = Query(default=None, description="Filter by station name or code"),
    db: Session = Depends(get_db),
) -> list[Station]:
    """List all metro stations ordered by name."""
    query = db.query(Station)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            Station.name.ilike(pattern) | Station.station_code.ilike(pattern)
        )
    return query.order_by(Station.name).all()


@router.get("/{station_id}")
def get_station_detail(station_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return detailed station metadata and served metro lines."""
    station = db.query(Station).filter(Station.id == station_id).first()
    if station is None:
        raise HTTPException(status_code=404, detail=f"Station {station_id} not found")

    lines = (
        db.query(MetroLine, LineStation.sequence_number)
        .join(LineStation, MetroLine.id == LineStation.line_id)
        .filter(LineStation.station_id == station_id)
        .all()
    )
    return {
        "id": station.id,
        "station_code": station.station_code,
        "name": station.name,
        "latitude": station.latitude,
        "longitude": station.longitude,
        "is_interchange": station.is_interchange,
        "has_rti_code": station.has_rti_code,
        "lines": [
            {
                "id": line.id,
                "line_code": line.line_code,
                "name": line.name,
                "color": line.color,
                "sequence_number": seq,
            }
            for line, seq in lines
        ],
    }
