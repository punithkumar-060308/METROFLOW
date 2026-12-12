"""ML demand prediction endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import SAVED_MODELS_DIR, get_station_predictions
from app.utils.file_io import read_json

router = APIRouter(prefix="/predictions", tags=["Demand Predictions"])


@router.get("")
def get_prediction_overview() -> dict[str, Any]:
    """Return trained model evaluation metrics and metadata."""
    meta_path = SAVED_MODELS_DIR / "model_metadata.json"
    if not meta_path.exists():
        return {"status": "not_trained", "metadata": None}
    return {"status": "ready", "metadata": read_json(meta_path)}


@router.get("/station/{station_id}")
def predict_for_station(
    station_id: int,
    horizon_hours: int = Query(default=24, ge=1, le=72),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Generate multi-hour demand forecast for a station."""
    return get_station_predictions(db=db, station_id=station_id, horizon_hours=horizon_hours)
