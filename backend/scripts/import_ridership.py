"""Validate, normalize, merge, and export BMRCL hourly ridership (entries & exits)."""

import argparse
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from app.utils.decorators import measure_execution_time
from app.utils.file_io import (
    create_provenance_record,
    ensure_file_exists,
    iter_dataframe_batches,
    validate_required_columns,
    write_json,
)
from app.utils.station_normalizer import StationNormalizer

logger = logging.getLogger("metroflow.import_ridership")

RIDERSHIP_SOURCE_URL = "https://github.com/Vonter/bmrcl-ridership-hourly"
RIDERSHIP_LICENSE = "RTI Public Data (BMRCL) / Community Repository"
REQUIRED_COLUMNS = ["Date", "Hour", "Station", "Ridership"]


def _clean_single_ridership_df(
    df: pd.DataFrame,
    metric_col: str,
    normalizer: StationNormalizer,
    invalid_records: list[dict[str, Any]],
    dataset_label: str,
) -> tuple[pd.DataFrame, int]:
    """Validate, normalize station names/codes, build ISO timestamps, and deduplicate."""
    validate_required_columns(df, REQUIRED_COLUMNS, dataset_label)

    cleaned_chunks: list[pd.DataFrame] = []
    for batch in iter_dataframe_batches(df, batch_size=15000):
        chunk = batch.copy()

        # Parse & validate Hour and Ridership
        chunk["Hour"] = pd.to_numeric(chunk["Hour"], errors="coerce")
        chunk["Ridership"] = pd.to_numeric(chunk["Ridership"], errors="coerce")
        chunk["parsed_date"] = pd.to_datetime(chunk["Date"], format="%Y-%m-%d", errors="coerce")

        bad_mask = (
            chunk["parsed_date"].isna()
            | chunk["Hour"].isna()
            | (chunk["Hour"] < 0)
            | (chunk["Hour"] > 23)
            | chunk["Ridership"].isna()
            | (chunk["Ridership"] < 0)
            | chunk["Station"].isna()
        )
        if bad_mask.any():
            for _, bad_row in chunk[bad_mask].head(50).iterrows():
                invalid_records.append(
                    {
                        "dataset": dataset_label,
                        "date": str(bad_row.get("Date")),
                        "hour": str(bad_row.get("Hour")),
                        "station": str(bad_row.get("Station")),
                        "reason": "invalid_date_hour_or_count",
                    }
                )
            chunk = chunk[~bad_mask]

        if chunk.empty:
            continue

        chunk["timestamp"] = (
            chunk["parsed_date"] + pd.to_timedelta(chunk["Hour"].astype(int), unit="h")
        ).dt.strftime("%Y-%m-%dT%H:00:00")
        chunk["station_name"] = chunk["Station"].astype(str).map(normalizer.resolve_name)
        chunk["station_code"] = chunk["station_name"].map(normalizer.resolve_code)

        missing_code = chunk["station_code"].isna()
        if missing_code.any():
            unmatched_names = chunk.loc[missing_code, "station_name"].unique().tolist()
            for uname in unmatched_names:
                invalid_records.append(
                    {
                        "dataset": dataset_label,
                        "station": uname,
                        "reason": "unmapped_station_code",
                    }
                )
            chunk = chunk[~missing_code]

        chunk[metric_col] = chunk["Ridership"].astype(int)
        cleaned_chunks.append(chunk[["station_code", "station_name", "timestamp", metric_col]])

    if not cleaned_chunks:
        return pd.DataFrame(columns=["station_code", "station_name", "timestamp", metric_col]), 0

    combined = pd.concat(cleaned_chunks, ignore_index=True)
    duplicate_count = int(combined.duplicated(subset=["station_code", "timestamp"]).sum())
    if duplicate_count > 0:
        combined = (
            combined.groupby(["station_code", "station_name", "timestamp"], as_index=False)[metric_col]
            .sum()
        )
    return combined, duplicate_count


@measure_execution_time
def run_ridership_import(
    raw_ridership_dir: Path,
    processed_dir: Path,
) -> dict[str, Any]:
    """Process raw BMRCL hourly entries & exits Parquet files into a unified dataset."""
    processed_dir.mkdir(parents=True, exist_ok=True)

    entries_path = ensure_file_exists(raw_ridership_dir / "station-hourly.parquet")
    exits_path = ensure_file_exists(raw_ridership_dir / "station-hourly-exits.parquet")
    codes_path = ensure_file_exists(raw_ridership_dir / "station-codes.csv")
    names_path = ensure_file_exists(raw_ridership_dir / "station-names.csv")

    normalizer = StationNormalizer.from_raw_files(codes_path, names_path)
    invalid_records: list[dict[str, Any]] = []

    raw_entries = pd.read_parquet(entries_path)
    raw_exits = pd.read_parquet(exits_path)

    entries_df, entries_dups = _clean_single_ridership_df(
        raw_entries, "entries", normalizer, invalid_records, "station-hourly.parquet"
    )
    exits_df, exits_dups = _clean_single_ridership_df(
        raw_exits, "exits", normalizer, invalid_records, "station-hourly-exits.parquet"
    )

    merged = entries_df.merge(
        exits_df,
        on=["station_code", "timestamp"],
        how="outer",
        suffixes=("_entry", "_exit"),
    )
    merged["station_name"] = merged["station_name_entry"].fillna(merged["station_name_exit"])

    has_entries = merged["entries"].notna()
    has_exits = merged["exits"].notna()
    merged["data_quality"] = "verified_rti"
    merged.loc[has_entries & ~has_exits, "data_quality"] = "partial_rti_entries_only"
    merged.loc[~has_entries & has_exits, "data_quality"] = "partial_rti_exits_only"

    merged["entries"] = merged["entries"].fillna(0).astype(int)
    merged["exits"] = merged["exits"].fillna(0).astype(int)

    final_df = merged[
        ["station_code", "station_name", "timestamp", "entries", "exits", "data_quality"]
    ].sort_values(["timestamp", "station_code"]).reset_index(drop=True)

    final_df.to_parquet(processed_dir / "ridership_hourly.parquet", index=False)
    final_df.to_csv(processed_dir / "ridership_hourly.csv", index=False)

    summary: dict[str, Any] = {
        "raw_entries_rows": len(raw_entries),
        "raw_exits_rows": len(raw_exits),
        "entries_duplicates_aggregated": entries_dups,
        "exits_duplicates_aggregated": exits_dups,
        "merged_rows": len(final_df),
        "unique_stations": int(final_df["station_code"].nunique()),
        "min_timestamp": str(final_df["timestamp"].min()) if not final_df.empty else None,
        "max_timestamp": str(final_df["timestamp"].max()) if not final_df.empty else None,
        "data_quality_breakdown": final_df["data_quality"].value_counts().to_dict(),
        "invalid_records_count": len(invalid_records),
        "invalid_records_sample": invalid_records[:25],
        "provenance": [
            create_provenance_record(
                source_name="Vonter/bmrcl-ridership-hourly (station-hourly.parquet)",
                source_url=RIDERSHIP_SOURCE_URL,
                license_name=RIDERSHIP_LICENSE,
                file_path=entries_path,
                description="BMRCL RTI station-wise hourly passenger entries",
                record_count=len(raw_entries),
            ),
            create_provenance_record(
                source_name="Vonter/bmrcl-ridership-hourly (station-hourly-exits.parquet)",
                source_url=RIDERSHIP_SOURCE_URL,
                license_name=RIDERSHIP_LICENSE,
                file_path=exits_path,
                description="BMRCL RTI station-wise hourly passenger exits",
                record_count=len(raw_exits),
            ),
        ],
    }
    write_json(processed_dir / "provenance_ridership.json", summary)
    return summary


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description="Import and clean BMRCL hourly ridership.")
    parser.add_argument("--raw-ridership-dir", type=Path, default=Path("data/raw/ridership"))
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    summary = run_ridership_import(args.raw_ridership_dir, args.processed_dir)
    logger.info(
        "Ridership import complete: %d merged rows across %d stations (%s to %s)",
        summary["merged_rows"],
        summary["unique_stations"],
        summary["min_timestamp"],
        summary["max_timestamp"],
    )


if __name__ == "__main__":
    main()
