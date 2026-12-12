"""Normalize and build the canonical master station table from GTFS and RTI station codes."""

import argparse
import logging
import re
from pathlib import Path
from typing import Any

import pandas as pd

from app.utils.decorators import measure_execution_time
from app.utils.file_io import (
    create_provenance_record,
    ensure_file_exists,
    validate_required_columns,
    write_json,
)
from app.utils.station_normalizer import StationNormalizer

logger = logging.getLogger("metroflow.import_stations")


def _fallback_station_code(gtfs_stop_id: str, station_name: str) -> str:
    """Generate a deterministic fallback code when a GTFS station has no RTI code yet."""
    cleaned = re.sub(r"[^A-Z0-9]", "", gtfs_stop_id.upper())
    if cleaned:
        return f"GTFS_{cleaned[:12]}"
    alpha = re.sub(r"[^A-Z0-9]", "", station_name.upper())
    return f"STN_{alpha[:8]}"


@measure_execution_time
def run_station_import(
    processed_dir: Path,
    raw_ridership_dir: Path,
) -> dict[str, Any]:
    """Create canonical stations_master dataset combining GTFS coordinates and RTI codes."""
    gtfs_stations_path = ensure_file_exists(processed_dir / "stations_gtfs.parquet")
    codes_path = ensure_file_exists(raw_ridership_dir / "station-codes.csv")
    names_path = ensure_file_exists(raw_ridership_dir / "station-names.csv")

    gtfs_df = pd.read_parquet(gtfs_stations_path)
    validate_required_columns(
        gtfs_df, ["gtfs_stop_id", "name", "latitude", "longitude", "is_interchange"], "stations_gtfs"
    )

    normalizer = StationNormalizer.from_raw_files(codes_path, names_path)

    rows: list[dict[str, Any]] = []
    unmatched_gtfs: list[str] = []
    seen_codes: set[str] = set()

    for _, row in gtfs_df.iterrows():
        raw_name = str(row["name"]).strip()
        canonical_name = normalizer.resolve_name(raw_name)
        code = normalizer.resolve_code(canonical_name)
        has_rti_code = code is not None
        if code is None:
            code = _fallback_station_code(str(row["gtfs_stop_id"]), canonical_name)
            unmatched_gtfs.append(raw_name)

        # Ensure uniqueness if two GTFS stops ever map to the same fallback
        if code in seen_codes:
            code = f"{code}_{str(row['gtfs_stop_id'])[:6].upper()}"
        seen_codes.add(code)

        rows.append(
            {
                "station_code": code,
                "name": canonical_name,
                "gtfs_stop_id": str(row["gtfs_stop_id"]),
                "latitude": float(row["latitude"]),
                "longitude": float(row["longitude"]),
                "is_interchange": bool(row["is_interchange"]),
                "has_rti_code": has_rti_code,
            }
        )

    master_df = pd.DataFrame(rows).sort_values("name").reset_index(drop=True)
    master_df.to_csv(processed_dir / "stations_master.csv", index=False)
    master_df.to_parquet(processed_dir / "stations_master.parquet", index=False)

    summary: dict[str, Any] = {
        "total_stations": len(master_df),
        "matched_rti_stations": int(master_df["has_rti_code"].sum()),
        "gtfs_only_stations": unmatched_gtfs,
        "provenance": [
            create_provenance_record(
                source_name="Vonter/bmrcl-ridership-hourly (station-codes.csv)",
                source_url="https://github.com/Vonter/bmrcl-ridership-hourly",
                license_name="RTI Public Data / CC0-1.0",
                file_path=codes_path,
                description="BMRCL station code to station name mapping",
            ),
            create_provenance_record(
                source_name="Vonter/bmrcl-ridership-hourly (station-names.csv)",
                source_url="https://github.com/Vonter/bmrcl-ridership-hourly",
                license_name="RTI Public Data / CC0-1.0",
                file_path=names_path,
                description="Legacy BMRCL station name alias mapping",
            ),
        ],
    }
    write_json(processed_dir / "provenance_stations.json", summary)
    return summary


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description="Build canonical stations_master dataset.")
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--raw-ridership-dir", type=Path, default=Path("data/raw/ridership"))
    args = parser.parse_args()
    summary = run_station_import(args.processed_dir, args.raw_ridership_dir)
    logger.info(
        "Station import complete: %d total (%d with RTI codes, %d GTFS-only)",
        summary["total_stations"],
        summary["matched_rti_stations"],
        len(summary["gtfs_only_stations"]),
    )


if __name__ == "__main__":
    main()
