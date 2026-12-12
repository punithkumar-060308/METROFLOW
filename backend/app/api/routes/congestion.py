"""Congestion detection endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import get_congestion_report

router = APIRouter(prefix="/congestion", tags=["Congestion"])


@router.get("")
def get_congestion(
    hour: int | None = Query(default=None, ge=0, le=23),
    train_capacity: int = Query(default=1200, ge=200, le=3000),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return estimated station and segment congestion with prototype disclaimers."""
    return get_congestion_report(db=db, target_hour=hour, train_capacity=train_capacity)
