"""Passenger demand analytics engine using Pandas and NumPy."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.models import LineStation, MetroLine, Ridership, Station
from app.utils.decorators import measure_execution_time


@dataclass(frozen=True)
class DemandFilter:
    """Filter criteria for passenger demand analytics."""

    station_id: int | None = None
    line_id: int | None = None
    start_date: date | None = None
    end_date: date | None = None
    day_type: str = "all"  # "all" | "weekday" | "weekend"


class DemandAnalysisEngine:
    """Analyzes historical BMRCL ridership without double-counting records."""

    def __init__(self, df: pd.DataFrame) -> None:
        self.df = df

    @classmethod
    @measure_execution_time
    def from_db(cls, db: Session, filters: DemandFilter | None = None) -> "DemandAnalysisEngine":
        """Load filtered ridership joined with station metadata into a DataFrame."""
        f = filters or DemandFilter()

        query = db.query(
            Ridership.station_id,
            Station.station_code,
            Station.name.label("station_name"),
            Ridership.timestamp,
            Ridership.entries,
            Ridership.exits,
            Ridership.data_quality,
        ).join(Station, Ridership.station_id == Station.id)

        if f.station_id is not None:
            query = query.filter(Ridership.station_id == f.station_id)

        if f.line_id is not None:
            station_ids_subq = (
                db.query(LineStation.station_id)
                .filter(LineStation.line_id == f.line_id)
                .distinct()
            )
            query = query.filter(Ridership.station_id.in_(station_ids_subq))

        if f.start_date is not None:
            start_dt = datetime.combine(f.start_date, datetime.min.time())
            query = query.filter(Ridership.timestamp >= start_dt)

        if f.end_date is not None:
            end_dt = datetime.combine(f.end_date, datetime.max.time())
            query = query.filter(Ridership.timestamp <= end_dt)

        rows = query.all()
        if not rows:
            empty = pd.DataFrame(
                columns=[
                    "station_id",
                    "station_code",
                    "station_name",
                    "timestamp",
                    "entries",
                    "exits",
                    "total_activity",
                    "data_quality",
                    "date",
                    "hour",
                    "day_of_week",
                    "is_weekend",
                ]
            )
            return cls(empty)

        df = pd.DataFrame(
            rows,
            columns=[
                "station_id",
                "station_code",
                "station_name",
                "timestamp",
                "entries",
                "exits",
                "data_quality",
            ],
        )
        # Ensure no duplicate (station_id, timestamp) rows cause double-counting
        df = df.drop_duplicates(subset=["station_id", "timestamp"]).copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df["date"] = df["timestamp"].dt.strftime("%Y-%m-%d")
        df["hour"] = df["timestamp"].dt.hour.astype(int)
        df["day_of_week"] = df["timestamp"].dt.day_of_week.astype(int)
        df["is_weekend"] = df["day_of_week"] >= 5
        df["total_activity"] = df["entries"] + df["exits"]

        if f.day_type == "weekday":
            df = df[~df["is_weekend"]].copy()
        elif f.day_type == "weekend":
            df = df[df["is_weekend"]].copy()

        return cls(df)

    def summary_stats(self) -> dict[str, Any]:
        """Return overall demand KPIs for the filtered dataset."""
        if self.df.empty:
            return {
                "record_count": 0,
                "unique_stations": 0,
                "total_entries": 0,
                "total_exits": 0,
                "avg_daily_entries": 0.0,
                "peak_hour": None,
                "date_range": None,
            }

        daily = self.daily_demand()
        hourly = self.hourly_profile()
        peak_row = max(hourly, key=lambda r: r["avg_entries"]) if hourly else None

        return {
            "record_count": int(len(self.df)),
            "unique_stations": int(self.df["station_id"].nunique()),
            "total_entries": int(self.df["entries"].sum()),
            "total_exits": int(self.df["exits"].sum()),
            "avg_daily_entries": round(float(np.mean([d["entries"] for d in daily])), 2)
            if daily
            else 0.0,
            "peak_hour": peak_row["hour"] if peak_row else None,
            "date_range": {
                "start": str(self.df["date"].min()),
                "end": str(self.df["date"].max()),
            },
        }

    def hourly_profile(self) -> list[dict[str, Any]]:
        """Aggregate average and total entries/exits by hour of day (0-23)."""
        if self.df.empty:
            return []
        grp = (
            self.df.groupby("hour", as_index=False)
            .agg(
                total_entries=("entries", "sum"),
                total_exits=("exits", "sum"),
                avg_entries=("entries", "mean"),
                avg_exits=("exits", "mean"),
            )
            .sort_values("hour")
        )
        return [
            {
                "hour": int(r.hour),
                "total_entries": int(r.total_entries),
                "total_exits": int(r.total_exits),
                "avg_entries": round(float(r.avg_entries), 2),
                "avg_exits": round(float(r.avg_exits), 2),
            }
            for r in grp.itertuples(index=False)
        ]

    def daily_demand(self) -> list[dict[str, Any]]:
        """Aggregate daily entries and exits sorted chronologically."""
        if self.df.empty:
            return []
        grp = (
            self.df.groupby(["date", "is_weekend"], as_index=False)
            .agg(entries=("entries", "sum"), exits=("exits", "sum"))
            .sort_values("date")
        )
        return [
            {
                "date": str(r.date),
                "is_weekend": bool(r.is_weekend),
                "entries": int(r.entries),
                "exits": int(r.exits),
            }
            for r in grp.itertuples(index=False)
        ]

    def station_ranking(self, limit: int = 20) -> list[dict[str, Any]]:
        """Return stations ranked by total passenger entries."""
        if self.df.empty:
            return []
        grp = (
            self.df.groupby(["station_id", "station_code", "station_name"], as_index=False)
            .agg(
                total_entries=("entries", "sum"),
                total_exits=("exits", "sum"),
                avg_hourly_entries=("entries", "mean"),
            )
            .sort_values("total_entries", ascending=False)
            .head(limit)
        )
        return [
            {
                "station_id": int(r.station_id),
                "station_code": str(r.station_code),
                "station_name": str(r.station_name),
                "total_entries": int(r.total_entries),
                "total_exits": int(r.total_exits),
                "avg_hourly_entries": round(float(r.avg_hourly_entries), 2),
            }
            for r in grp.itertuples(index=False)
        ]

    def weekday_vs_weekend(self) -> dict[str, Any]:
        """Compare average daily demand on weekdays versus weekends."""
        if self.df.empty:
            return {"weekday": None, "weekend": None}
        daily = (
            self.df.groupby(["date", "is_weekend"], as_index=False)
            .agg(entries=("entries", "sum"), exits=("exits", "sum"))
        )
        result: dict[str, Any] = {}
        for label, flag in [("weekday", False), ("weekend", True)]:
            sub = daily[daily["is_weekend"] == flag]
            result[label] = {
                "days_count": int(len(sub)),
                "avg_daily_entries": round(float(sub["entries"].mean()), 2) if not sub.empty else 0.0,
                "avg_daily_exits": round(float(sub["exits"].mean()), 2) if not sub.empty else 0.0,
            }
        return result

    def corridor_demand(self, db: Session) -> list[dict[str, Any]]:
        """Compute corridor-level demand by attributing each station to its line(s)."""
        if self.df.empty:
            return []
        station_totals = (
            self.df.groupby("station_id", as_index=False)
            .agg(entries=("entries", "sum"), exits=("exits", "sum"))
        )
        line_rows = (
            db.query(
                MetroLine.id.label("line_id"),
                MetroLine.line_code,
                MetroLine.name.label("line_name"),
                MetroLine.color,
                LineStation.station_id,
            )
            .join(LineStation, MetroLine.id == LineStation.line_id)
            .all()
        )
        if not line_rows:
            return []
        ls_df = pd.DataFrame(
            line_rows,
            columns=["line_id", "line_code", "line_name", "color", "station_id"],
        )
        # Split interchange station entries equally across served lines to avoid double-counting
        ls_df["line_count"] = ls_df.groupby("station_id")["line_id"].transform("count")
        merged = ls_df.merge(station_totals, on="station_id", how="inner")
        merged["attributed_entries"] = merged["entries"] / merged["line_count"]
        merged["attributed_exits"] = merged["exits"] / merged["line_count"]

        corr = (
            merged.groupby(["line_id", "line_code", "line_name", "color"], as_index=False)
            .agg(
                station_count=("station_id", "nunique"),
                attributed_entries=("attributed_entries", "sum"),
                attributed_exits=("attributed_exits", "sum"),
            )
            .sort_values("attributed_entries", ascending=False)
        )
        return [
            {
                "line_id": int(r.line_id),
                "line_code": str(r.line_code),
                "line_name": str(r.line_name),
                "color": str(r.color),
                "station_count": int(r.station_count),
                "attributed_entries": int(round(r.attributed_entries)),
                "attributed_exits": int(round(r.attributed_exits)),
            }
            for r in corr.itertuples(index=False)
        ]
