"""DemandPredictor class for loading trained models and forecasting hourly demand."""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from app.utils.exceptions import MissingDatasetError, PredictionFailureError
from app.utils.file_io import ensure_file_exists, read_json
from ml.feature_engineering import FEATURE_COLUMNS, VERIFIED_HOLIDAYS_2025


class DemandPredictor:
    """Loads persisted ML demand model and generates multi-hour station forecasts."""

    def __init__(self, model: Any, metadata: dict[str, Any]) -> None:
        self.model = model
        self.metadata = metadata

    @classmethod
    def from_saved_dir(cls, saved_models_dir: Path) -> "DemandPredictor":
        """Load best_demand_model.joblib and model_metadata.json."""
        model_path = saved_models_dir / "best_demand_model.joblib"
        meta_path = saved_models_dir / "model_metadata.json"
        if not model_path.exists() or not meta_path.exists():
            raise MissingDatasetError(
                f"Trained model artifacts missing in {saved_models_dir}. Run train_models.py first."
            )
        ensure_file_exists(model_path)
        model = joblib.load(model_path)
        metadata = read_json(meta_path)
        return cls(model=model, metadata=metadata)

    def predict_station_horizon(
        self,
        station_id: int,
        recent_history: pd.DataFrame,
        horizon_hours: int = 24,
        start_timestamp: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Generate recursive hourly demand forecasts for a single station."""
        if recent_history.empty:
            raise PredictionFailureError(
                f"No recent historical ridership available for station_id={station_id}"
            )

        hist = recent_history.sort_values("timestamp").copy()
        hist["timestamp"] = pd.to_datetime(hist["timestamp"])
        entries_series = hist["entries"].astype(float).tolist()
        last_exit = float(hist["exits"].iloc[-1])
        base_ts = start_timestamp or (hist["timestamp"].iloc[-1].to_pydatetime() + timedelta(hours=1))

        forecasts: list[dict[str, Any]] = []
        for step in range(horizon_hours):
            ts = base_ts + timedelta(hours=step)
            lag_1h = entries_series[-1]
            lag_24h = entries_series[-24] if len(entries_series) >= 24 else entries_series[0]
            roll_3h = sum(entries_series[-3:]) / min(3, len(entries_series))
            roll_24h = sum(entries_series[-24:]) / min(24, len(entries_series))

            row = pd.DataFrame(
                [
                    {
                        "station_id": station_id,
                        "hour": ts.hour,
                        "day_of_week": ts.weekday(),
                        "month": ts.month,
                        "is_weekend": int(ts.weekday() >= 5),
                        "is_verified_holiday": int(
                            ts.strftime("%Y-%m-%d") in VERIFIED_HOLIDAYS_2025
                        ),
                        "lag_1h_entries": lag_1h,
                        "lag_24h_entries": lag_24h,
                        "lag_1h_exits": last_exit,
                        "rolling_mean_3h_entries": roll_3h,
                        "rolling_mean_24h_entries": roll_24h,
                    }
                ],
                columns=FEATURE_COLUMNS,
            )
            pred_val = max(0.0, float(self.model.predict(row)[0]))
            entries_series.append(pred_val)
            forecasts.append(
                {
                    "station_id": station_id,
                    "forecast_timestamp": ts.isoformat(),
                    "predicted_demand": round(pred_val, 2),
                    "model_version": self.metadata["model_version"],
                    "is_estimated": True,
                }
            )
        return forecasts
