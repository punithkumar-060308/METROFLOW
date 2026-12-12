"""Automated tests for Phase 2 data collection, normalization, and validation."""

from pathlib import Path

import pandas as pd
import pytest

from app.utils.exceptions import DataValidationError, MissingDatasetError
from app.utils.file_io import (
    ensure_file_exists,
    iter_dataframe_batches,
    validate_required_columns,
)
from app.utils.station_normalizer import StationNormalizer
from scripts.import_gtfs import haversine_km, parse_gtfs_time_to_minutes
from scripts.import_ridership import _clean_single_ridership_df
from scripts.validate_data import validate_processed_datasets


def test_ensure_file_exists_raises_missing_dataset(tmp_path: Path) -> None:
    with pytest.raises(MissingDatasetError):
        ensure_file_exists(tmp_path / "nonexistent.parquet")


def test_validate_required_columns_raises_on_missing() -> None:
    df = pd.DataFrame({"Date": ["2025-08-01"], "Hour": [8]})
    with pytest.raises(DataValidationError):
        validate_required_columns(df, ["Date", "Hour", "Station", "Ridership"], "test_df")


def test_iter_dataframe_batches_splits_evenly() -> None:
    df = pd.DataFrame({"x": list(range(10))})
    batches = list(iter_dataframe_batches(df, batch_size=4))
    assert [len(b) for b in batches] == [4, 4, 2]


def test_gtfs_helpers() -> None:
    assert parse_gtfs_time_to_minutes("25:15:30") == pytest.approx(25 * 60 + 15.5)
    assert parse_gtfs_time_to_minutes("invalid") is None
    # Majestic to MG Road is roughly ~3.2 km
    dist = haversine_km(12.9756, 77.5728, 12.9755, 77.6066)
    assert 3.0 < dist < 4.5


def test_station_normalizer_resolves_aliases() -> None:
    codes_path = Path("data/raw/ridership/station-codes.csv")
    names_path = Path("data/raw/ridership/station-names.csv")
    if not codes_path.exists() or not names_path.exists():
        pytest.skip("Raw station mapping CSVs not present")

    normalizer = StationNormalizer.from_raw_files(codes_path, names_path)
    assert normalizer.resolve_name("MG Road") == "Mahatma Gandhi Road"
    assert normalizer.resolve_code("MG Road") == "MGRD"
    assert normalizer.resolve_code("Kempegowda") == "KGWA"


def test_clean_single_ridership_df_handles_invalid_and_duplicates() -> None:
    codes_path = Path("data/raw/ridership/station-codes.csv")
    names_path = Path("data/raw/ridership/station-names.csv")
    if not codes_path.exists() or not names_path.exists():
        pytest.skip("Raw station mapping CSVs not present")

    normalizer = StationNormalizer.from_raw_files(codes_path, names_path)
    raw = pd.DataFrame(
        [
            {"Date": "2025-08-01", "Hour": 8, "Station": "MG Road", "Ridership": 100},
            {"Date": "2025-08-01", "Hour": 8, "Station": "Mahatma Gandhi Road", "Ridership": 50},
            {"Date": "2025-08-01", "Hour": 25, "Station": "MG Road", "Ridership": 10},
            {"Date": "2025-08-01", "Hour": 9, "Station": "MG Road", "Ridership": -5},
        ]
    )
    invalid: list[dict[str, str]] = []
    cleaned, dup_count = _clean_single_ridership_df(
        raw, "entries", normalizer, invalid, "unit_test"
    )
    assert dup_count == 1
    assert len(cleaned) == 1
    assert int(cleaned.iloc[0]["entries"]) == 150
    assert cleaned.iloc[0]["station_code"] == "MGRD"
    assert len(invalid) == 2


def test_processed_datasets_pass_validation() -> None:
    processed_dir = Path("data/processed")
    if not (processed_dir / "ridership_hourly.parquet").exists():
        pytest.skip("Processed datasets not generated yet")

    report = validate_processed_datasets(processed_dir)
    assert report["status"] == "passed"
    assert report["counts"]["metro_lines"] == 4
    assert report["counts"]["stations_master"] == 88
    assert report["counts"]["ridership_hourly"] == 95616
    assert report["ridership_codes_not_in_gtfs_master"] == []
