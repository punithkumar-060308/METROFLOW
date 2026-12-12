"""Metro line endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import LineStation, MetroLine, Station
from app.schemas import MetroLineOut

router = APIRouter(prefix="/lines", tags=["Metro Lines"])


@router.get("", response_model=list[MetroLineOut])
def list_lines(db: Session = Depends(get_db)) -> list[MetroLine]:
    """List all Bengaluru Namma Metro lines."""
    return db.query(MetroLine).order_by(MetroLine.id).all()


@router.get("/{line_id}")
def get_line_detail(line_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return metro line metadata and ordered station sequence."""
    line = db.query(MetroLine).filter(MetroLine.id == line_id).first()
    if line is None:
        raise HTTPException(status_code=404, detail=f"Metro line {line_id} not found")

    stations = (
        db.query(Station, LineStation.sequence_number)
        .join(LineStation, Station.id == LineStation.station_id)
        .filter(LineStation.line_id == line_id)
        .order_by(LineStation.sequence_number)
        .all()
    )
    return {
        "id": line.id,
        "line_code": line.line_code,
        "name": line.name,
        "color": line.color,
        "description": line.description,
        "stations": [
            {
                "id": s.id,
                "station_code": s.station_code,
                "name": s.name,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "is_interchange": s.is_interchange,
                "sequence_number": seq,
            }
            for s, seq in stations
        ],
    }
