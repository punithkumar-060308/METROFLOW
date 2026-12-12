"""Metro network domain representation loaded from the database."""

from dataclasses import dataclass, field
from sqlalchemy.orm import Session

from app.models import MetroLine, Station, StationConnection
from app.utils.exceptions import InvalidStationError


@dataclass(frozen=True)
class StationNode:
    """In-memory representation of a metro station."""

    id: int
    station_code: str
    name: str
    latitude: float
    longitude: float
    is_interchange: bool
    has_rti_code: bool


@dataclass(frozen=True)
class LineInfo:
    """In-memory representation of a metro line."""

    id: int
    line_code: str
    name: str
    color: str


@dataclass(frozen=True)
class TrackEdge:
    """Directed connection between two stations on a specific metro line."""

    from_station_id: int
    to_station_id: int
    line_id: int
    line_code: str
    distance_km: float
    travel_time_minutes: float
    is_interchange: bool


@dataclass
class MetroNetwork:
    """Complete Bengaluru Namma Metro network loaded from SQLAlchemy."""

    stations: dict[int, StationNode] = field(default_factory=dict)
    stations_by_code: dict[str, StationNode] = field(default_factory=dict)
    lines: dict[int, LineInfo] = field(default_factory=dict)
    edges: list[TrackEdge] = field(default_factory=list)

    @classmethod
    def from_db(cls, db: Session) -> "MetroNetwork":
        """Load stations, lines, and directed connections from the database."""
        lines = {
            row.id: LineInfo(
                id=row.id,
                line_code=row.line_code,
                name=row.name,
                color=row.color,
            )
            for row in db.query(MetroLine).all()
        }

        stations: dict[int, StationNode] = {}
        stations_by_code: dict[str, StationNode] = {}
        for row in db.query(Station).all():
            node = StationNode(
                id=row.id,
                station_code=row.station_code,
                name=row.name,
                latitude=row.latitude,
                longitude=row.longitude,
                is_interchange=row.is_interchange,
                has_rti_code=row.has_rti_code,
            )
            stations[node.id] = node
            stations_by_code[node.station_code] = node

        edges: list[TrackEdge] = []
        for conn in db.query(StationConnection).all():
            line_info = lines.get(conn.line_id)
            if not line_info:
                continue
            edges.append(
                TrackEdge(
                    from_station_id=conn.from_station_id,
                    to_station_id=conn.to_station_id,
                    line_id=conn.line_id,
                    line_code=line_info.line_code,
                    distance_km=conn.distance_km,
                    travel_time_minutes=conn.travel_time_minutes,
                    is_interchange=conn.is_interchange,
                )
            )

        return cls(
            stations=stations,
            stations_by_code=stations_by_code,
            lines=lines,
            edges=edges,
        )

    def get_station(self, station_id: int) -> StationNode:
        """Return StationNode by ID or raise InvalidStationError."""
        if station_id not in self.stations:
            raise InvalidStationError(f"Station ID {station_id} does not exist in network")
        return self.stations[station_id]

    def get_interchange_stations(self) -> list[StationNode]:
        """Return all interchange stations in the network."""
        return [s for s in self.stations.values() if s.is_interchange]
