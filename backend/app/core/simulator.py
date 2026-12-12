"""Live Metro Operations Simulation Engine (simulated operational environment)."""

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.congestion import CongestionAnalyzer
from app.core.network import MetroNetwork
from app.models import LineStation, SimulatedTrain, SimulationEvent, SimulationSession
from app.utils.exceptions import InvalidRouteError, InvalidStationError, MetroflowError


class TrainSimulationEngine:
    """Simulates metro trains moving across the real 88-station Namma Metro network."""

    SIMULATION_DISCLAIMER = (
        "SIMULATED OPERATIONS: Train positions, delays, disruptions, and passenger loads "
        "are simulated from GTFS topology and historical RTI demand averages — not live BMRCL telemetry."
    )
    DWELL_SECONDS = 25.0
    DEFAULT_SEGMENT_MINUTES = 2.5

    @staticmethod
    def _load_line_sequences(db: Session) -> dict[int, list[int]]:
        rows = (
            db.query(LineStation.line_id, LineStation.station_id, LineStation.sequence_number)
            .order_by(LineStation.line_id, LineStation.sequence_number)
            .all()
        )
        sequences: dict[int, list[int]] = {}
        for lid, sid, _ in rows:
            sequences.setdefault(int(lid), []).append(int(sid))
        return sequences

    @staticmethod
    def _build_edge_lookup(network: MetroNetwork) -> dict[tuple[int, int, int], float]:
        return {
            (e.line_id, e.from_station_id, e.to_station_id): max(0.5, e.travel_time_minutes)
            for e in network.edges
        }

    @staticmethod
    def _load_station_load_estimates(db: Session) -> dict[int, int]:
        report = CongestionAnalyzer().analyze(db)
        return {
            item["station_id"]: int(round(item["estimated_passenger_load"] * 0.15))
            for item in report.get("station_congestion", [])
        }

    @staticmethod
    def _classify_load(load: int, capacity: int) -> str:
        ratio = load / max(capacity, 1)
        if ratio < 0.50:
            return "Low"
        if ratio < 0.75:
            return "Moderate"
        if ratio < 0.90:
            return "High"
        return "Critical"

    def start_session(
        self,
        db: Session,
        *,
        session_name: str = "Namma Metro Operations Simulation",
        simulation_speed: float = 2.0,
        trains_per_line: int = 4,
        created_by: int | None = None,
    ) -> SimulationSession:
        """Create and initialize a new simulation session with trains on all lines."""
        # Close any previously running sessions
        active = db.query(SimulationSession).filter(SimulationSession.status.in_(["running", "paused"])).all()
        for s in active:
            s.status = "stopped"
            s.ended_at = datetime.now(timezone.utc)

        session = SimulationSession(
            session_name=session_name,
            status="running",
            simulation_speed=simulation_speed,
            blocked_station_ids=[],
            created_by=created_by,
        )
        db.add(session)
        db.flush()

        network = MetroNetwork.from_db(db)
        sequences = self._load_line_sequences(db)
        load_map = self._load_station_load_estimates(db)

        for line_id, stn_ids in sequences.items():
            line = network.lines.get(line_id)
            if not line or len(stn_ids) < 2:
                continue

            count = min(trains_per_line, max(2, len(stn_ids) // 2))
            for idx in range(count):
                direction = "forward" if idx % 2 == 0 else "reverse"
                pos_idx = (idx * max(1, (len(stn_ids) - 1) // count)) % (len(stn_ids) - 1)
                if direction == "reverse":
                    pos_idx = len(stn_ids) - 1 - pos_idx
                    next_idx = max(0, pos_idx - 1)
                else:
                    next_idx = min(len(stn_ids) - 1, pos_idx + 1)

                cur_id = stn_ids[pos_idx]
                nxt_id = stn_ids[next_idx]
                cur_stn = network.get_station(cur_id)
                est_load = min(1150, max(120, load_map.get(cur_id, 350)))

                train = SimulatedTrain(
                    session_id=session.id,
                    train_code=f"{line.line_code[:3]}-{idx + 1:02d}",
                    line_id=line_id,
                    current_station_id=cur_id,
                    next_station_id=nxt_id,
                    direction=direction,
                    status="Running",
                    progress=0.15 * ((idx % 3) + 1),
                    dwell_remaining_seconds=0.0,
                    latitude=cur_stn.latitude,
                    longitude=cur_stn.longitude,
                    delay_minutes=0.0,
                    estimated_load=est_load,
                    capacity=1200,
                )
                db.add(train)

        db.add(
            SimulationEvent(
                session_id=session.id,
                event_type="start",
                description=f"Simulation session '{session_name}' started at {simulation_speed}x speed.",
                event_metadata={"simulation_speed": simulation_speed},
            )
        )
        db.commit()
        db.refresh(session)
        return session

    def get_latest_session(self, db: Session) -> SimulationSession | None:
        """Return the most recent simulation session."""
        return db.query(SimulationSession).order_by(SimulationSession.id.desc()).first()

    def step(
        self,
        db: Session,
        session_id: int,
        elapsed_seconds: float = 2.0,
    ) -> dict[str, Any]:
        """Advance all running trains in the session by elapsed_seconds * simulation_speed."""
        session = db.query(SimulationSession).filter(SimulationSession.id == session_id).first()
        if session is None:
            raise MetroflowError(f"Simulation session {session_id} not found")

        network = MetroNetwork.from_db(db)
        sequences = self._load_line_sequences(db)
        edge_times = self._build_edge_lookup(network)
        blocked = set(session.blocked_station_ids or [])

        if session.status == "running":
            sim_dt = elapsed_seconds * session.simulation_speed
            trains = db.query(SimulatedTrain).filter(SimulatedTrain.session_id == session.id).all()

            for train in trains:
                if train.status in ("Disrupted", "Completed", "Scheduled"):
                    continue

                seq = sequences.get(train.line_id, [])
                if len(seq) < 2:
                    continue

                # Check disruption at current or next station
                if train.current_station_id in blocked or (
                    train.next_station_id is not None and train.next_station_id in blocked
                ):
                    train.status = "Disrupted"
                    train.updated_at = datetime.now(timezone.utc)
                    continue

                # Handle station dwell
                if train.status == "At Station":
                    train.dwell_remaining_seconds = max(0.0, train.dwell_remaining_seconds - sim_dt)
                    if train.dwell_remaining_seconds <= 0.0:
                        train.status = "Delayed" if train.delay_minutes > 0 else "Running"
                    train.updated_at = datetime.now(timezone.utc)
                    continue

                if train.next_station_id is None:
                    continue

                seg_minutes = edge_times.get(
                    (train.line_id, train.current_station_id, train.next_station_id),
                    self.DEFAULT_SEGMENT_MINUTES,
                )
                seg_seconds = max(30.0, seg_minutes * 60.0)
                train.progress += sim_dt / seg_seconds

                if train.progress >= 1.0:
                    # Arrived at next_station_id
                    train.current_station_id = train.next_station_id
                    train.progress = 0.0
                    train.status = "At Station"
                    train.dwell_remaining_seconds = self.DWELL_SECONDS

                    cur_idx = seq.index(train.current_station_id)
                    if train.direction == "forward":
                        if cur_idx + 1 < len(seq):
                            next_id = seq[cur_idx + 1]
                        else:
                            train.direction = "reverse"
                            next_id = seq[cur_idx - 1]
                    else:
                        if cur_idx - 1 >= 0:
                            next_id = seq[cur_idx - 1]
                        else:
                            train.direction = "forward"
                            next_id = seq[cur_idx + 1]

                    # Verify edge validity
                    if (train.line_id, train.current_station_id, next_id) not in edge_times and (
                        train.line_id,
                        next_id,
                        train.current_station_id,
                    ) not in edge_times:
                        raise InvalidRouteError(
                            f"Disconnected stations {train.current_station_id} -> {next_id}"
                        )
                    train.next_station_id = next_id

                # Interpolate coordinates between current_station and next_station
                u_stn = network.get_station(train.current_station_id)
                v_stn = (
                    network.get_station(train.next_station_id)
                    if train.next_station_id in network.stations
                    else u_stn
                )
                frac = min(1.0, max(0.0, train.progress))
                train.latitude = round(u_stn.latitude + (v_stn.latitude - u_stn.latitude) * frac, 6)
                train.longitude = round(u_stn.longitude + (v_stn.longitude - u_stn.longitude) * frac, 6)
                train.updated_at = datetime.now(timezone.utc)

            db.commit()

        return self.build_state_payload(db, session)

    def set_status(self, db: Session, session_id: int, new_status: str) -> SimulationSession:
        session = db.query(SimulationSession).filter(SimulationSession.id == session_id).first()
        if session is None:
            raise MetroflowError(f"Simulation session {session_id} not found")
        session.status = new_status
        if new_status == "stopped":
            session.ended_at = datetime.now(timezone.utc)
        db.add(
            SimulationEvent(
                session_id=session.id,
                event_type=new_status,
                description=f"Simulation {new_status}.",
                event_metadata={"status": new_status},
            )
        )
        db.commit()
        db.refresh(session)
        return session

    def apply_delay(
        self,
        db: Session,
        session_id: int,
        train_id: int,
        delay_minutes: float,
    ) -> dict[str, Any]:
        train = (
            db.query(SimulatedTrain)
            .filter(SimulatedTrain.id == train_id, SimulatedTrain.session_id == session_id)
            .first()
        )
        if train is None:
            raise MetroflowError(f"Simulated train {train_id} not found in session {session_id}")

        train.delay_minutes += delay_minutes
        train.status = "Delayed"
        train.updated_at = datetime.now(timezone.utc)

        # Identify downstream trains on the same line & direction
        downstream = (
            db.query(SimulatedTrain)
            .filter(
                SimulatedTrain.session_id == session_id,
                SimulatedTrain.line_id == train.line_id,
                SimulatedTrain.direction == train.direction,
                SimulatedTrain.id != train.id,
            )
            .all()
        )
        downstream_codes = [t.train_code for t in downstream]

        db.add(
            SimulationEvent(
                session_id=session_id,
                train_id=train.id,
                station_id=train.current_station_id,
                event_type="delay",
                description=(
                    f"Simulated {delay_minutes:.0f}-min delay applied to {train.train_code}. "
                    f"Downstream trains potentially affected: {', '.join(downstream_codes) or 'none'}."
                ),
                event_metadata={
                    "delay_minutes": delay_minutes,
                    "downstream_trains": downstream_codes,
                    "is_simulated": True,
                },
            )
        )
        db.commit()
        return {"train_code": train.train_code, "delay_minutes": train.delay_minutes, "downstream_trains": downstream_codes}

    def apply_disruption(
        self,
        db: Session,
        session_id: int,
        station_id: int,
        reason: str = "Simulated station stoppage",
    ) -> dict[str, Any]:
        session = db.query(SimulationSession).filter(SimulationSession.id == session_id).first()
        if session is None:
            raise MetroflowError(f"Simulation session {session_id} not found")

        network = MetroNetwork.from_db(db)
        if station_id not in network.stations:
            raise InvalidStationError(f"Station ID {station_id} not found")
        stn = network.get_station(station_id)

        blocked = list(session.blocked_station_ids or [])
        if station_id not in blocked:
            blocked.append(station_id)
        session.blocked_station_ids = blocked

        affected = (
            db.query(SimulatedTrain)
            .filter(
                SimulatedTrain.session_id == session_id,
                (SimulatedTrain.current_station_id == station_id)
                | (SimulatedTrain.next_station_id == station_id),
            )
            .all()
        )
        for t in affected:
            t.status = "Disrupted"
            t.updated_at = datetime.now(timezone.utc)

        db.add(
            SimulationEvent(
                session_id=session_id,
                station_id=station_id,
                event_type="disruption",
                description=f"Simulated disruption at {stn.name}: {reason} ({len(affected)} train(s) impacted).",
                event_metadata={"station_id": station_id, "affected_train_ids": [t.id for t in affected], "is_simulated": True},
            )
        )
        db.commit()
        return {"station_name": stn.name, "affected_trains": len(affected)}

    def build_state_payload(self, db: Session, session: SimulationSession) -> dict[str, Any]:
        """Serialize full simulation session, trains, KPIs, and recent events."""
        network = MetroNetwork.from_db(db)
        edge_times = self._build_edge_lookup(network)
        trains = (
            db.query(SimulatedTrain)
            .filter(SimulatedTrain.session_id == session.id)
            .order_by(SimulatedTrain.line_id, SimulatedTrain.train_code)
            .all()
        )
        events = (
            db.query(SimulationEvent)
            .filter(SimulationEvent.session_id == session.id)
            .order_by(SimulationEvent.id.desc())
            .limit(30)
            .all()
        )

        now = datetime.now(timezone.utc)
        serialized_trains: list[dict[str, Any]] = []
        for t in trains:
            cur_stn = network.stations.get(t.current_station_id)
            nxt_stn = network.stations.get(t.next_station_id) if t.next_station_id else None
            line = network.lines.get(t.line_id)
            seg_min = (
                edge_times.get((t.line_id, t.current_station_id, t.next_station_id), self.DEFAULT_SEGMENT_MINUTES)
                if t.next_station_id
                else 0.0
            )
            rem_min = max(0.0, seg_min * (1.0 - t.progress)) + t.delay_minutes
            eta = (now + timedelta(minutes=rem_min)).isoformat()
            load_ratio = round(t.estimated_load / max(t.capacity, 1), 3)

            serialized_trains.append(
                {
                    "id": t.id,
                    "train_code": t.train_code,
                    "line_id": t.line_id,
                    "line_code": line.line_code if line else "",
                    "line_color": line.color if line else "#38bdf8",
                    "current_station_id": t.current_station_id,
                    "current_station_name": cur_stn.name if cur_stn else "",
                    "next_station_id": t.next_station_id,
                    "next_station_name": nxt_stn.name if nxt_stn else "",
                    "direction": t.direction,
                    "status": t.status,
                    "progress": round(t.progress, 3),
                    "latitude": t.latitude,
                    "longitude": t.longitude,
                    "delay_minutes": t.delay_minutes,
                    "estimated_arrival_time": eta,
                    "estimated_passenger_load": t.estimated_load,
                    "capacity": t.capacity,
                    "load_ratio": load_ratio,
                    "load_level": self._classify_load(t.estimated_load, t.capacity),
                    "is_simulated": True,
                }
            )

        return {
            "disclaimer": self.SIMULATION_DISCLAIMER,
            "session": {
                "id": session.id,
                "session_name": session.session_name,
                "status": session.status,
                "simulation_speed": session.simulation_speed,
                "blocked_station_ids": session.blocked_station_ids or [],
                "started_at": session.started_at.isoformat(),
            },
            "kpis": {
                "active_trains": len(serialized_trains),
                "running_trains": sum(1 for t in serialized_trains if t["status"] in ("Running", "At Station")),
                "delayed_trains": sum(1 for t in serialized_trains if t["status"] == "Delayed"),
                "disrupted_services": sum(1 for t in serialized_trains if t["status"] == "Disrupted"),
            },
            "trains": serialized_trains,
            "events": [
                {
                    "id": e.id,
                    "event_type": e.event_type,
                    "description": e.description,
                    "event_timestamp": e.event_timestamp.isoformat(),
                    "train_id": e.train_id,
                    "station_id": e.station_id,
                }
                for e in events
            ],
        }
