"""Time-series feature engineering without data leakage."""

import pandas as pd

# Verified national/state holidays within the Aug-Sep 2025 dataset window
VERIFIED_HOLIDAYS_2025: set[str] = {
    "2025-08-15",  # Independence Day
    "2025-08-27",  # Ganesh Chaturthi (Karnataka public holiday)
}

FEATURE_COLUMNS: list[str] = [
    "station_id",
    "hour",
    "day_of_week",
    "month",
    "is_weekend",
    "is_verified_holiday",
    "lag_1h_entries",
    "lag_24h_entries",
    "lag_1h_exits",
    "rolling_mean_3h_entries",
    "rolling_mean_24h_entries",
]

TARGET_COLUMN = "entries"


def build_time_series_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create calendar, lag, and rolling features strictly from past observations."""
    data = df.sort_values(["station_id", "timestamp"]).copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"])

    data["hour"] = data["timestamp"].dt.hour.astype(int)
    data["day_of_week"] = data["timestamp"].dt.day_of_week.astype(int)
    data["month"] = data["timestamp"].dt.month.astype(int)
    data["is_weekend"] = (data["day_of_week"] >= 5).astype(int)
    data["is_verified_holiday"] = (
        data["timestamp"].dt.strftime("%Y-%m-%d").isin(VERIFIED_HOLIDAYS_2025).astype(int)
    )

    grp = data.groupby("station_id")
    # Strict shift(1) before rolling/lagging prevents future target leakage
    data["lag_1h_entries"] = grp["entries"].shift(1)
    data["lag_24h_entries"] = grp["entries"].shift(24)
    data["lag_1h_exits"] = grp["exits"].shift(1)
    data["rolling_mean_3h_entries"] = grp["entries"].transform(
        lambda s: s.shift(1).rolling(window=3, min_periods=1).mean()
    )
    data["rolling_mean_24h_entries"] = grp["entries"].transform(
        lambda s: s.shift(1).rolling(window=24, min_periods=1).mean()
    )

    # Drop rows lacking 24h lag history so all features are well-defined
    featured = data.dropna(subset=FEATURE_COLUMNS + [TARGET_COLUMN]).reset_index(drop=True)
    return featured
