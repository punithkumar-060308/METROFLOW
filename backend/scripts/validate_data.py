"""Validate all processed Phase 2 datasets for schema, bounds, and referential integrity."""

import argparse
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from app.utils.exceptions import DataValidationError
from app.utils.file_io import ensure_file_exists, validate_required_columns, write_json

logger = logging.getLogger("metroflow.validate_data")

# Bounding box for Bengaluru Metropolitan Region
BLR_LAT_MIN, BLR_LAT_MAX = 12.70, 13.25
BLR_LON_MIN, BLR_LON_MAX = 77.35, 77.85


def validate_processed_datasets(processed_dir: Path) -> dict[str, Any]:
    """Run schema, range, uniqueness, and cross-table integrity checks on processed files."""
    files = {
        "metro_lines": ensure_file_exists(processed_dir / "metro_lines.parquet"),
        "stations_master": ensure_file_exists(processed_dir / "stations_master.parquet"),
        "line_stations_gtfs": ensure_file_exists(processed_dir / "line_stations_gtfs.parquet"),
        "station_connections_gtfs": ensure_file_exists(
            processed_dir / "station_connections_gtfs.parquet"
        ),
        "ridership_hourly": ensure_file_exists(processed_dir / "ridership_hourly.parquet"),
    }

    lines_df = pd.read_parquet(files["metro_lines"])
    stations_df = pd.read_parquet(files["stations_master"])
    line_stations_df = pd.read_parquet(files["line_stations_gtfs"])
    conns_df = pd.read_parquet(files["station_connections_gtfs"])
    ridership_df = pd.read_parquet(files["ridership_hourly"])

    validate_required_columns(lines_df, ["line_code", "name", "color"], "metro_lines")
    validate_required_columns(
        stations_df,
        ["station_code", "name", "gtfs_stop_id", "latitude", "longitude", "is_interchange"],
        "stations_master",
    )
    validate_required_columns(
        line_stations_df, ["line_code", "gtfs_stop_id", "sequence_number"], "line_stations_gtfs"
    )
    validate_required_columns(
        conns_df,
        ["line_code", "from_gtfs_stop_id", "to_gtfs_stop_id", "distance_km", "travel_time_minutes"],
        "station_connections_gtfs",
    )
    validate_required_columns(
        ridership_df,
        ["station_code", "station_name", "timestamp", "entries", "exits", "data_quality"],
        "ridership_hourly",
    )

    # Coordinate bounds check
    bad_coords = stations_df[
        ~stations_df["latitude"].between(BLR_LAT_MIN, BLR_LAT_MAX)
        | ~stations_df["longitude"].between(BLR_LON_MIN, BLR_LON_MAX)
    ]
    if not bad_coords.empty:
        raise DataValidationError(
            f"Stations outside Bengaluru coordinate bounds: {bad_coords['name'].tolist()}"
        )

    # Uniqueness checks
    if stations_df["station_code"].duplicated().any():
        raise DataValidationError("Duplicate station_code found in stations_master")
    if ridership_df.duplicated(subset=["station_code", "timestamp"]).any():
        raise DataValidationError("Duplicate (station_code, timestamp) found in ridership_hourly")

    # Non-negative checks
    if (ridership_df["entries"] < 0).any() or (ridership_df["exits"] < 0).any():
        raise DataValidationError("Negative ridership counts found in ridership_hourly")
    if (conns_df["distance_km"] <= 0).any() or (conns_df["travel_time_minutes"] <= 0).any():
        raise DataValidationError("Non-positive distance or travel time in station_connections_gtfs")

    # Referential integrity: ridership station_codes vs stations_master
    master_codes = set(stations_df["station_code"])
    ridership_codes = set(ridership_df["station_code"])
    unmatched_ridership_codes = sorted(ridership_codes - master_codes)

    report: dict[str, Any] = {
        "status": "passed",
        "counts": {
            "metro_lines": len(lines_df),
            "stations_master": len(stations_df),
            "line_stations_gtfs": len(line_stations_df),
            "station_connections_gtfs": len(conns_df),
            "ridership_hourly": len(ridership_df),
        },
        "ridership_codes_not_in_gtfs_master": unmatched_ridership_codes,
    }
    write_json(processed_dir / "validation_report.json", report)
    return report


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description="Validate processed Phase 2 datasets.")
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    report = validate_processed_datasets(args.processed_dir)
    logger.info("Validation passed: %s", report["counts"])
    if report["ridership_codes_not_in_gtfs_master"]:
        logger.warning(
            "Ridership station codes not matched to GTFS master: %s",
            report["ridership_codes_not_in_gtfs_master"],
        )


if __name__ == "__main__":
    main()
