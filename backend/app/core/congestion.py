"""Congestion detection and load-ratio estimation engine (prototype assumptions)."""

from dataclasses import dataclass
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from app.core.network import MetroNetwork
from app.models import LineStation, Ridership, Station, TrainSchedule
from app.utils.decorators import measure_execution_time


@dataclass(frozen=True)
class CongestionConfig:
    """Configurable prototype capacity and threshold assumptions."""

    train_capacity: int = 1200  # Usable passenger capacity per 6-coach train (assumption)
    default_headway_minutes: float = 8.0
    low_threshold: float = 0.50
    moderate_threshold: float = 0.75
    high_threshold: float = 0.90
    directional_split: float = 0.55  # Share of flow in dominant peak direction


class CongestionAnalyzer:
    """Estimates station demand pressure and segment load ratios."""

    PROTOTYPE_DISCLAIMER = (
        "Load ratios and congestion levels are prototype estimates derived from historical "
        "station entries/exits, GTFS headway assumptions, and configured train capacity "
        "(not official BMRCL train occupancy telemetry)."
    )

    def __init__(self, config: CongestionConfig | None = None) -> None:
        self.config = config or CongestionConfig()

    def classify_load_ratio(self, load_ratio: float) -> str:
        """Classify load ratio into Low, Moderate, High, or Critical."""
        if load_ratio < self.config.low_threshold:
            return "Low"
        if load_ratio < self.config.moderate_threshold:
            return "Moderate"
        if load_ratio < self.config.high_threshold:
            return "High"
        return "Critical"

    @measure_execution_time
    def analyze(self, db: Session, target_hour: int | None = None) -> dict[str, Any]:
        """Compute station-wise congestion, segment load estimates, alerts, and heatmap."""
        network = MetroNetwork.from_db(db)

        # Average hourly entries & exits per (station_id, hour)
        rows = db.query(
            Ridership.station_id,
            Ridership.timestamp,
            Ridership.entries,
            Ridership.exits,
        ).all()
        if not rows:
            return {
                "disclaimer": self.PROTOTYPE_DISCLAIMER,
                "station_congestion": [],
                "segment_loads": [],
                "alerts": [],
                "heatmap": [],
            }

        df = pd.DataFrame(rows, columns=["station_id", "timestamp", "entries", "exits"])
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df["hour"] = df["timestamp"].dt.hour.astype(int)

        # Published GTFS average headway per line_id
        sched_rows = db.query(TrainSchedule.line_id, TrainSchedule.headway_minutes).all()
        line_headway: dict[int, float] = {}
        if sched_rows:
            sdf = pd.DataFrame(sched_rows, columns=["line_id", "headway_minutes"])
            for lid, grp in sdf.groupby("line_id"):
                pos = grp[grp["headway_minutes"] > 0]["headway_minutes"]
                line_headway[int(lid)] = float(pos.mean()) if not pos.empty else self.config.default_headway_minutes

        # Map each station to its primary line capacity per hour
        ls_rows = db.query(LineStation.station_id, LineStation.line_id).all()
        station_lines: dict[int, list[int]] = {}
        for sid, lid in ls_rows:
            station_lines.setdefault(int(sid), []).append(int(lid))

        def _station_hourly_capacity(sid: int) -> float:
            lids = station_lines.get(sid, [])
            if not lids:
                trains_per_hr = 60.0 / self.config.default_headway_minutes
                return trains_per_hr * self.config.train_capacity
            total_cap = 0.0
            for lid in lids:
                hw = line_headway.get(lid, self.config.default_headway_minutes)
                trains_per_hr = 60.0 / max(hw, 1.0)
                total_cap += trains_per_hr * self.config.train_capacity
            return total_cap

        hourly_station = (
            df.groupby(["station_id", "hour"], as_index=False)
            .agg(avg_entries=("entries", "mean"), avg_exits=("exits", "mean"))
        )

        # Peak hour per station (or filtered hour)
        if target_hour is not None:
            focus_df = hourly_station[hourly_station["hour"] == target_hour].copy()
        else:
            idx = hourly_station.groupby("station_id")["avg_entries"].idxmax()
            focus_df = hourly_station.loc[idx].copy()

        station_congestion: list[dict[str, Any]] = []
        station_flow_map: dict[int, float] = {}
        for r in focus_df.itertuples(index=False):
            sid = int(r.station_id)
            stn = network.stations.get(sid)
            if not stn:
                continue
            cap = _station_hourly_capacity(sid)
            # Account for both boarding and alighting directional flow
            net_directional_load = max(float(r.avg_entries), float(r.avg_exits)) * self.config.directional_split * 2.0
            load_ratio = round(net_directional_load / cap, 4) if cap > 0 else 0.0
            level = self.classify_load_ratio(load_ratio)
            station_flow_map[sid] = net_directional_load

            station_congestion.append(
                {
                    "station_id": sid,
                    "station_code": stn.station_code,
                    "station_name": stn.name,
                    "hour": int(r.hour),
                    "measured_avg_entries": round(float(r.avg_entries), 1),
                    "measured_avg_exits": round(float(r.avg_exits), 1),
                    "estimated_passenger_load": round(net_directional_load, 1),
                    "usable_hourly_capacity": round(cap, 1),
                    "estimated_load_ratio": load_ratio,
                    "congestion_level": level,
                    "is_estimated": True,
                }
            )

        station_congestion.sort(key=lambda x: x["estimated_load_ratio"], reverse=True)

        # Segment-wise estimated load
        segment_loads: list[dict[str, Any]] = []
        for edge in network.edges:
            from_stn = network.stations.get(edge.from_station_id)
            to_stn = network.stations.get(edge.to_station_id)
            if not from_stn or not to_stn:
                continue
            hw = line_headway.get(edge.line_id, self.config.default_headway_minutes)
            seg_cap = (60.0 / max(hw, 1.0)) * self.config.train_capacity
            u_flow = station_flow_map.get(edge.from_station_id, 0.0)
            v_flow = station_flow_map.get(edge.to_station_id, 0.0)
            est_seg_load = (u_flow + v_flow) * 0.5
            seg_ratio = round(est_seg_load / seg_cap, 4) if seg_cap > 0 else 0.0
            segment_loads.append(
                {
                    "line_id": edge.line_id,
                    "line_code": edge.line_code,
                    "from_station_id": edge.from_station_id,
                    "from_station_name": from_stn.name,
                    "to_station_id": edge.to_station_id,
                    "to_station_name": to_stn.name,
                    "estimated_segment_load": round(est_seg_load, 1),
                    "segment_hourly_capacity": round(seg_cap, 1),
                    "estimated_load_ratio": seg_ratio,
                    "congestion_level": self.classify_load_ratio(seg_ratio),
                    "is_estimated": True,
                }
            )
        segment_loads.sort(key=lambda x: x["estimated_load_ratio"], reverse=True)

        alerts = [
            s for s in station_congestion if s["congestion_level"] in ("High", "Critical")
        ]

        # Top 15 stations x 24 hours heatmap
        top_station_ids = [s["station_id"] for s in station_congestion[:15]]
        hm_df = hourly_station[hourly_station["station_id"].isin(top_station_ids)]
        heatmap: list[dict[str, Any]] = []
        for r in hm_df.itertuples(index=False):
            sid = int(r.station_id)
            stn = network.stations.get(sid)
            if not stn:
                continue
            cap = _station_hourly_capacity(sid)
            est_load = max(float(r.avg_entries), float(r.avg_exits)) * self.config.directional_split * 2.0
            ratio = round(est_load / cap, 4) if cap > 0 else 0.0
            heatmap.append(
                {
                    "station_id": sid,
                    "station_code": stn.station_code,
                    "station_name": stn.name,
                    "hour": int(r.hour),
                    "estimated_load_ratio": ratio,
                    "congestion_level": self.classify_load_ratio(ratio),
                }
            )

        return {
            "disclaimer": self.PROTOTYPE_DISCLAIMER,
            "thresholds": {
                "low": f"< {self.config.low_threshold}",
                "moderate": f"{self.config.low_threshold} - {self.config.moderate_threshold}",
                "high": f"{self.config.moderate_threshold} - {self.config.high_threshold}",
                "critical": f">= {self.config.high_threshold}",
            },
            "station_congestion": station_congestion,
            "segment_loads": segment_loads[:40],
            "alerts": alerts,
            "heatmap": heatmap,
        }
