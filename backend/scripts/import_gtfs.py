"""Import, validate, and extract structured network & schedule tables from Namma Metro GTFS."""

import argparse
import logging
import math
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

logger = logging.getLogger("metroflow.import_gtfs")

GTFS_SOURCE_URL = "https://github.com/Vonter/bmrcl-gtfs"
GTFS_LICENSE = "CC0-1.0 / Public Community GTFS (unofficial; intermediate timings estimated)"


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometers between two coordinates."""
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * radius_km * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def parse_gtfs_time_to_minutes(time_str: str) -> float | None:
    """Convert GTFS HH:MM:SS (supports >=24h) into minutes since service start."""
    if not isinstance(time_str, str) or ":" not in time_str:
        return None
    parts = time_str.strip().split(":")
    if len(parts) != 3:
        return None
    try:
        hours, minutes, seconds = int(parts[0]), int(parts[1]), int(parts[2])
        return hours * 60.0 + minutes + seconds / 60.0
    except ValueError:
        return None


def _extract_lines(routes_df: pd.DataFrame) -> pd.DataFrame:
    validate_required_columns(
        routes_df, ["route_id", "route_short_name", "route_long_name", "route_color"], "routes.txt"
    )
    lines = routes_df[["route_id", "route_short_name", "route_long_name", "route_color"]].copy()
    lines = lines.drop_duplicates(subset=["route_id"]).reset_index(drop=True)
    lines.columns = ["line_code", "name", "description", "color"]
    lines["color"] = lines["color"].astype(str).apply(lambda c: f"#{c.lstrip('#').upper()}")
    return lines


def _extract_parent_stations(
    stops_df: pd.DataFrame,
    trips_df: pd.DataFrame,
    stop_times_df: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, str], list[dict[str, Any]]]:
    validate_required_columns(
        stops_df, ["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type"], "stops.txt"
    )
    invalid_records: list[dict[str, Any]] = []

    parent_mask = stops_df["location_type"] == 1.0
    parents = stops_df.loc[parent_mask, ["stop_id", "stop_name", "stop_lat", "stop_lon"]].copy()

    # Check missing coordinates
    missing_coords = parents["stop_lat"].isna() | parents["stop_lon"].isna()
    for _, bad in parents[missing_coords].iterrows():
        invalid_records.append({"file": "stops.txt", "stop_id": bad["stop_id"], "reason": "missing_coordinates"})

    parents = parents[~missing_coords].drop_duplicates(subset=["stop_id"]).reset_index(drop=True)
    parents = parents.rename(
        columns={
            "stop_id": "gtfs_stop_id",
            "stop_name": "name",
            "stop_lat": "latitude",
            "stop_lon": "longitude",
        }
    )

    # Map platform stop_id -> parent_station stop_id
    platform_to_parent: dict[str, str] = {}
    for _, row in stops_df.iterrows():
        sid = str(row["stop_id"]).strip()
        parent = str(row["parent_station"]).strip() if pd.notna(row["parent_station"]) else ""
        if row.get("location_type") == 1.0:
            platform_to_parent[sid] = sid
        elif parent:
            platform_to_parent[sid] = parent

    # Identify interchange stations (served by >1 distinct route_id)
    st_with_route = stop_times_df[["trip_id", "stop_id"]].merge(
        trips_df[["trip_id", "route_id"]], on="trip_id", how="left"
    )
    st_with_route["parent_stop_id"] = st_with_route["stop_id"].astype(str).map(platform_to_parent)
    route_counts = (
        st_with_route.dropna(subset=["parent_stop_id", "route_id"])
        .groupby("parent_stop_id")["route_id"]
        .nunique()
    )
    parents["is_interchange"] = parents["gtfs_stop_id"].map(lambda s: bool(route_counts.get(s, 0) > 1))
    return parents, platform_to_parent, invalid_records


def _extract_line_sequences_and_connections(
    trips_df: pd.DataFrame,
    stop_times_df: pd.DataFrame,
    stations_df: pd.DataFrame,
    platform_to_parent: dict[str, str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    validate_required_columns(
        trips_df, ["trip_id", "route_id", "direction_id"], "trips.txt"
    )
    validate_required_columns(
        stop_times_df, ["trip_id", "stop_id", "stop_sequence", "arrival_time", "departure_time"], "stop_times.txt"
    )

    st = stop_times_df.copy()
    st["parent_stop_id"] = st["stop_id"].astype(str).map(platform_to_parent)
    st = st.dropna(subset=["parent_stop_id"])
    st["arr_min"] = st["arrival_time"].astype(str).map(parse_gtfs_time_to_minutes)
    st["dep_min"] = st["departure_time"].astype(str).map(parse_gtfs_time_to_minutes)

    merged = st.merge(trips_df[["trip_id", "route_id", "direction_id"]], on="trip_id", how="inner")

    # Select the longest trip per (route_id, direction_id) for canonical station sequence
    trip_lengths = merged.groupby(["route_id", "direction_id", "trip_id"])["stop_sequence"].count().reset_index()
    rep_trips = (
        trip_lengths.sort_values("stop_sequence", ascending=False)
        .drop_duplicates(subset=["route_id", "direction_id"])
    )

    line_station_rows: list[dict[str, Any]] = []
    # Use direction_id == 0 (or first available) for canonical line_stations ordering
    canonical_trips = rep_trips.sort_values("direction_id").drop_duplicates(subset=["route_id"])
    for _, rtrip in canonical_trips.iterrows():
        seq_df = merged[merged["trip_id"] == rtrip["trip_id"]].sort_values("stop_sequence")
        for seq_idx, (_, srow) in enumerate(seq_df.iterrows(), start=1):
            line_station_rows.append(
                {
                    "line_code": rtrip["route_id"],
                    "gtfs_stop_id": srow["parent_stop_id"],
                    "sequence_number": seq_idx,
                }
            )
    line_stations_df = pd.DataFrame(line_station_rows).drop_duplicates(
        subset=["line_code", "gtfs_stop_id"]
    ).reset_index(drop=True)

    # Compute median segment travel times across all trips per (route_id, from_stop, to_stop)
    merged_sorted = merged.sort_values(["trip_id", "stop_sequence"]).copy()
    merged_sorted["next_stop"] = merged_sorted.groupby("trip_id")["parent_stop_id"].shift(-1)
    merged_sorted["next_arr_min"] = merged_sorted.groupby("trip_id")["arr_min"].shift(-1)
    segments = merged_sorted.dropna(subset=["next_stop", "dep_min", "next_arr_min"]).copy()
    segments["travel_time_minutes"] = segments["next_arr_min"] - segments["dep_min"]
    segments = segments[segments["travel_time_minutes"] > 0]

    agg_segments = (
        segments.groupby(["route_id", "parent_stop_id", "next_stop"])["travel_time_minutes"]
        .median()
        .reset_index()
    )

    coord_map = stations_df.set_index("gtfs_stop_id")[["latitude", "longitude"]].to_dict("index")
    conn_rows: list[dict[str, Any]] = []
    for _, seg in agg_segments.iterrows():
        u = seg["parent_stop_id"]
        v = seg["next_stop"]
        if u == v or u not in coord_map or v not in coord_map:
            continue
        dist_km = haversine_km(
            float(coord_map[u]["latitude"]),
            float(coord_map[u]["longitude"]),
            float(coord_map[v]["latitude"]),
            float(coord_map[v]["longitude"]),
        )
        conn_rows.append(
            {
                "line_code": seg["route_id"],
                "from_gtfs_stop_id": u,
                "to_gtfs_stop_id": v,
                "distance_km": round(dist_km, 4),
                "travel_time_minutes": round(float(seg["travel_time_minutes"]), 2),
                "data_quality": "gtfs_timetable_derived",
            }
        )
    connections_df = pd.DataFrame(conn_rows).drop_duplicates(
        subset=["line_code", "from_gtfs_stop_id", "to_gtfs_stop_id"]
    ).reset_index(drop=True)

    return line_stations_df, connections_df


def _extract_schedule_summary(
    trips_df: pd.DataFrame,
    stop_times_df: pd.DataFrame,
    calendar_df: pd.DataFrame,
) -> pd.DataFrame:
    first_stops = (
        stop_times_df.sort_values(["trip_id", "stop_sequence"])
        .groupby("trip_id", as_index=False)
        .first()[["trip_id", "departure_time"]]
    )
    first_stops["dep_min"] = first_stops["departure_time"].astype(str).map(parse_gtfs_time_to_minutes)
    trip_starts = trips_df.merge(first_stops, on="trip_id", how="inner").dropna(subset=["dep_min"])

    # Compute average headway per (route_id, service_id, direction_id)
    rows: list[dict[str, Any]] = []
    for (route_id, service_id, direction_id), grp in trip_starts.groupby(
        ["route_id", "service_id", "direction_id"]
    ):
        deps = grp["dep_min"].sort_values().to_list()
        if len(deps) < 2:
            continue
        diffs = [deps[i + 1] - deps[i] for i in range(len(deps) - 1) if deps[i + 1] > deps[i]]
        avg_headway = round(sum(diffs) / len(diffs), 2) if diffs else 0.0
        start_h, start_m = divmod(int(deps[0]), 60)
        end_h, end_m = divmod(int(deps[-1]), 60)
        rows.append(
            {
                "line_code": route_id,
                "service_id": service_id,
                "direction_id": int(direction_id),
                "trip_count": len(deps),
                "start_time": f"{start_h:02d}:{start_m:02d}",
                "end_time": f"{end_h:02d}:{end_m:02d}",
                "avg_headway_minutes": avg_headway,
                "data_quality": "gtfs_unofficial_schedule",
            }
        )
    sched_df = pd.DataFrame(rows)
    if not calendar_df.empty and not sched_df.empty:
        sched_df = sched_df.merge(
            calendar_df[["service_id", "monday", "saturday", "sunday", "start_date", "end_date"]],
            on="service_id",
            how="left",
        )
    return sched_df


@measure_execution_time
def run_gtfs_import(raw_gtfs_dir: Path, processed_dir: Path) -> dict[str, Any]:
    """Process raw Namma Metro GTFS files into cleaned CSV/Parquet outputs."""
    processed_dir.mkdir(parents=True, exist_ok=True)

    required_files = ["routes.txt", "stops.txt", "trips.txt", "stop_times.txt", "calendar.txt"]
    loaded: dict[str, pd.DataFrame] = {}
    provenance_files: list[dict[str, Any]] = []

    for fname in required_files:
        fpath = ensure_file_exists(raw_gtfs_dir / fname)
        df = pd.read_csv(fpath)
        loaded[fname] = df
        provenance_files.append(
            create_provenance_record(
                source_name="Vonter/bmrcl-gtfs",
                source_url=GTFS_SOURCE_URL,
                license_name=GTFS_LICENSE,
                file_path=fpath,
                description=f"Namma Metro GTFS feed file: {fname}",
                record_count=len(df),
            )
        )

    lines_df = _extract_lines(loaded["routes.txt"])
    stations_df, platform_to_parent, invalid_records = _extract_parent_stations(
        loaded["stops.txt"], loaded["trips.txt"], loaded["stop_times.txt"]
    )
    line_stations_df, connections_df = _extract_line_sequences_and_connections(
        loaded["trips.txt"], loaded["stop_times.txt"], stations_df, platform_to_parent
    )
    schedules_df = _extract_schedule_summary(
        loaded["trips.txt"], loaded["stop_times.txt"], loaded["calendar.txt"]
    )

    outputs = {
        "metro_lines": lines_df,
        "stations_gtfs": stations_df,
        "line_stations_gtfs": line_stations_df,
        "station_connections_gtfs": connections_df,
        "train_schedules_gtfs": schedules_df,
    }
    for name, df in outputs.items():
        df.to_csv(processed_dir / f"{name}.csv", index=False)
        df.to_parquet(processed_dir / f"{name}.parquet", index=False)

    summary: dict[str, Any] = {
        "lines_count": len(lines_df),
        "parent_stations_count": len(stations_df),
        "interchange_stations_count": int(stations_df["is_interchange"].sum()),
        "line_station_mappings_count": len(line_stations_df),
        "directed_connections_count": len(connections_df),
        "schedule_summaries_count": len(schedules_df),
        "invalid_records_count": len(invalid_records),
        "invalid_records": invalid_records,
        "provenance": provenance_files,
    }
    write_json(processed_dir / "provenance_gtfs.json", summary)
    return summary


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description="Import and process Namma Metro GTFS.")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw/gtfs"))
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    summary = run_gtfs_import(args.raw_dir, args.processed_dir)
    logger.info(
        "GTFS import complete: %d lines, %d stations (%d interchanges), %d connections",
        summary["lines_count"],
        summary["parent_stations_count"],
        summary["interchange_stations_count"],
        summary["directed_connections_count"],
    )


if __name__ == "__main__":
    main()
