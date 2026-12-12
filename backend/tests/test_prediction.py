"""Tests for Phase 5 ML demand forecasting pipeline."""

from pathlib import Path

import pandas as pd
import pytest

from app.utils.exceptions import PredictionFailureError
from ml.feature_engineering import FEATURE_COLUMNS, build_time_series_features
from ml.predict import DemandPredictor
from ml.train import ModelFactory, chronological_split


def test_model_factory_creates_all_candidates_and_rejects_unknown() -> None:
    for name in ["moving_average", "linear_regression", "random_forest", "gradient_boosting"]:
        model = ModelFactory.create(name)
        assert model is not None

    with pytest.raises(PredictionFailureError):
        ModelFactory.create("unknown_model")


def test_chronological_split_has_no_future_leakage() -> None:
    timestamps = pd.date_range("2025-08-01", periods=60, freq="h")
    df = pd.DataFrame(
        {
            "station_id": [1] * 60,
            "timestamp": timestamps,
            "entries": [100 + i for i in range(60)],
            "exits": [90 + i for i in range(60)],
        }
    )
    featured = build_time_series_features(df)
    assert all(col in featured.columns for col in FEATURE_COLUMNS)

    train_df, test_df = chronological_split(featured, train_ratio=0.8)
    assert train_df["timestamp"].max() < test_df["timestamp"].min()


def test_saved_model_loads_and_forecasts() -> None:
    saved_dir = Path("ml/saved_models")
    if not (saved_dir / "best_demand_model.joblib").exists():
        pytest.skip("Saved model not trained yet")

    predictor = DemandPredictor.from_saved_dir(saved_dir)
    assert "best_metrics" in predictor.metadata
    assert predictor.metadata["best_metrics"]["r2"] > 0.5

    hist = pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-09-29 00:00:00", periods=24, freq="h"),
            "entries": [200 + (h * 25 if 7 <= h <= 20 else 10) for h in range(24)],
            "exits": [180 + (h * 20 if 7 <= h <= 20 else 10) for h in range(24)],
        }
    )
    forecasts = predictor.predict_station_horizon(station_id=1, recent_history=hist, horizon_hours=12)
    assert len(forecasts) == 12
    assert all(f["predicted_demand"] >= 0 for f in forecasts)
    assert all(f["is_estimated"] is True for f in forecasts)
