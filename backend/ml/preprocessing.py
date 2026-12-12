"""Preprocessing utilities for historical ridership forecasting."""

from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from app.models import Ridership, Station
from app.utils.file_io import ensure_file_exists


def load_ridership_history(
    db: Session | None = None,
    parquet_path: Path | None = None,
) -> pd.DataFrame:
    """Load chronological hourly ridership data from DB or processed Parquet."""
    if db is not None:
        rows = (
            db.query(
                Ridership.station_id,
                Station.station_code,
                Station.name.label("station_name"),
                Ridership.timestamp,
                Ridership.entries,
                Ridership.exits,
            )
            .join(Station, Ridership.station_id == Station.id)
            .order_by(Ridership.station_id, Ridership.timestamp)
            .all()
        )
        df = pd.DataFrame(
            rows,
            columns=["station_id", "station_code", "station_name", "timestamp", "entries", "exits"],
        )
    elif parquet_path is not None:
        ensure_file_exists(parquet_path)
        raw = pd.read_parquet(parquet_path)
        df = raw.copy()
        df["station_id"] = df["station_code"].astype("category").cat.codes + 1
    else:
        raise ValueError("Either db session or parquet_path must be provided")

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.drop_duplicates(subset=["station_id", "timestamp"]).sort_values(
        ["station_id", "timestamp"]
    )
    df["entries"] = pd.to_numeric(df["entries"], errors="coerce").fillna(0).astype(float)
    df["exits"] = pd.to_numeric(df["exits"], errors="coerce").fillna(0).astype(float)
    return df.reset_index(drop=True)
