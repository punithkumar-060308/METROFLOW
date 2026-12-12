"""Load validated Phase 2 processed datasets into the SQLAlchemy database."""

import argparse
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import (
    DataSource,
    LineStation,
    MetroLine,
    Ridership,
    Station,
    StationConnection,
    TrainSchedule,
)
from app.utils.decorators import measure_execution_time
from app.utils.file_io import ensure_file_exists, iter_dataframe_batches, read_json

logger = logging.getLogger("metroflow.load_database")


def _upsert_data_sources(db: Session, processed_dir: Path) -> dict[str, int]:
    """Insert provenance records into data_sources and return source_name -> id map."""
    source_map: dict[str, int] = {}
    for prov_file in ["provenance_gtfs.json", "provenance_stations.json", "provenance_ridership.json"]:
        prov_path = processed_dir / prov_file
        if not prov_path.exists():
            continue
        payload = read_json(prov_path)
        for rec in payload.get("provenance", []):
            existing = db.query(DataSource).filter_by(checksum=rec["checksum_sha256"]).first()
            if existing is None:
                existing = DataSource(
                    source_name=rec["source_name"],
                    source_url=rec["source_url"],
                    license=rec["license"],
                    retrieved_at=datetime.fromisoformat(rec["retrieved_at"]),
                    file_name=rec["file_name"],
                    checksum=rec["checksum_sha256"],
                    description=rec.get("description"),
                )
                db.add(existing)
                db.flush()
            source_map[rec["source_name"]] = existing.id
    return source_map


@measure_execution_time
def load_all_to_db(db: Session, processed_dir: Path) -> dict[str, Any]:
    """Idempotently load lines, stations, connections, schedules, and ridership."""
    source_map = _upsert_data_sources(db, processed_dir)
    gtfs_source_id = next(
        (sid for name, sid in source_map.items() if "bmrcl-gtfs" in name), None
    )
    ridership_source_id = next(
        (sid for name, sid in source_map.items() if "station-hourly.parquet" in name), None
    )

    # 1. Metro Lines
    lines_df = pd.read_parquet(ensure_file_exists(processed_dir / "metro_lines.parquet"))
    line_code_to_id: dict[str, int] = {}
    for _, row in lines_df.iterrows():
        line = db.query(MetroLine).filter_by(line_code=row["line_code"]).first()
        if line is None:
            line = MetroLine(
                line_code=str(row["line_code"]),
                name=str(row["name"]),
                color=str(row["color"]),
                description=str(row["description"]),
            )
            db.add(line)
            db.flush()
        line_code_to_id[line.line_code] = line.id

    # 2. Stations
    stations_df = pd.read_parquet(ensure_file_exists(processed_dir / "stations_master.parquet"))
    gtfs_to_station_id: dict[str, int] = {}
    code_to_station_id: dict[str, int] = {}
    for _, row in stations_df.iterrows():
        stn = db.query(Station).filter_by(station_code=row["station_code"]).first()
        if stn is None:
            stn = Station(
                station_code=str(row["station_code"]),
                name=str(row["name"]),
                gtfs_stop_id=str(row["gtfs_stop_id"]),
                latitude=float(row["latitude"]),
                longitude=float(row["longitude"]),
                is_interchange=bool(row["is_interchange"]),
                has_rti_code=bool(row["has_rti_code"]),
            )
            db.add(stn)
            db.flush()
        gtfs_to_station_id[str(row["gtfs_stop_id"])] = stn.id
        code_to_station_id[stn.station_code] = stn.id

    # 3. Line Stations
    ls_df = pd.read_parquet(ensure_file_exists(processed_dir / "line_stations_gtfs.parquet"))
    ls_inserted = 0
    if db.query(LineStation).count() == 0:
        for _, row in ls_df.iterrows():
            lid = line_code_to_id.get(str(row["line_code"]))
            sid = gtfs_to_station_id.get(str(row["gtfs_stop_id"]))
            if lid and sid:
                db.add(
                    LineStation(
                        line_id=lid,
                        station_id=sid,
                        sequence_number=int(row["sequence_number"]),
                    )
                )
                ls_inserted += 1
        db.flush()

    # 4. Station Connections
    conns_df = pd.read_parquet(ensure_file_exists(processed_dir / "station_connections_gtfs.parquet"))
    conns_inserted = 0
    if db.query(StationConnection).count() == 0:
        interchange_ids = {
            s.id for s in db.query(Station).filter(Station.is_interchange.is_(True)).all()
        }
        for _, row in conns_df.iterrows():
            lid = line_code_to_id.get(str(row["line_code"]))
            u_id = gtfs_to_station_id.get(str(row["from_gtfs_stop_id"]))
            v_id = gtfs_to_station_id.get(str(row["to_gtfs_stop_id"]))
            if lid and u_id and v_id:
                db.add(
                    StationConnection(
                        from_station_id=u_id,
                        to_station_id=v_id,
                        line_id=lid,
                        distance_km=float(row["distance_km"]),
                        travel_time_minutes=float(row["travel_time_minutes"]),
                        is_interchange=(u_id in interchange_ids or v_id in interchange_ids),
                        data_quality=str(row["data_quality"]),
                    )
                )
                conns_inserted += 1
        db.flush()

    # 5. Train Schedules (GTFS summary)
    sched_df = pd.read_parquet(ensure_file_exists(processed_dir / "train_schedules_gtfs.parquet"))
    sched_inserted = 0
    if db.query(TrainSchedule).count() == 0:
        for _, row in sched_df.iterrows():
            lid = line_code_to_id.get(str(row["line_code"]))
            if lid:
                db.add(
                    TrainSchedule(
                        line_id=lid,
                        service_pattern=str(row["service_id"]),
                        start_time=str(row["start_time"]),
                        end_time=str(row["end_time"]),
                        headway_minutes=float(row["avg_headway_minutes"]),
                        schedule_type="published_gtfs",
                        source_id=gtfs_source_id,
                    )
                )
                sched_inserted += 1
        db.flush()

    # 6. Ridership (batched bulk insert)
    ridership_inserted = 0
    if db.query(Ridership).count() == 0:
        rid_df = pd.read_parquet(ensure_file_exists(processed_dir / "ridership_hourly.parquet"))
        rid_df["station_id"] = rid_df["station_code"].map(code_to_station_id)
        rid_df = rid_df.dropna(subset=["station_id"]).copy()
        rid_df["station_id"] = rid_df["station_id"].astype(int)
        rid_df["ts_dt"] = pd.to_datetime(rid_df["timestamp"])

        for batch in iter_dataframe_batches(rid_df, batch_size=10000):
            mappings = [
                {
                    "station_id": int(r.station_id),
                    "timestamp": r.ts_dt.to_pydatetime(),
                    "entries": int(r.entries),
                    "exits": int(r.exits),
                    "source_id": ridership_source_id,
                    "data_quality": str(r.data_quality),
                }
                for r in batch.itertuples(index=False)
            ]
            db.bulk_insert_mappings(Ridership, mappings)
            ridership_inserted += len(mappings)

    db.commit()
    return {
        "lines_total": db.query(MetroLine).count(),
        "stations_total": db.query(Station).count(),
        "line_stations_inserted": ls_inserted,
        "connections_inserted": conns_inserted,
        "schedules_inserted": sched_inserted,
        "ridership_inserted": ridership_inserted,
        "ridership_total": db.query(Ridership).count(),
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description="Load processed Phase 2 datasets into DB.")
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()

    with SessionLocal() as db:
        summary = load_all_to_db(db, args.processed_dir)
    logger.info("Database load complete: %s", summary)


if __name__ == "__main__":
    main()
