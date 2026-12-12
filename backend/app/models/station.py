"""Station and StationConnection ORM models."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Station(Base):
    """Represents a Namma Metro station node."""

    __tablename__ = "stations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    station_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    gtfs_stop_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    is_interchange: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    has_rti_code: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    line_stations: Mapped[list["LineStation"]] = relationship(
        back_populates="station", cascade="all, delete-orphan"
    )


class StationConnection(Base):
    """Directed edge between adjacent stations on a metro line."""

    __tablename__ = "station_connections"
    __table_args__ = (
        UniqueConstraint(
            "from_station_id", "to_station_id", "line_id", name="uq_station_connection"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    from_station_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("stations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    to_station_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("stations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    line_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("metro_lines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    travel_time_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    is_interchange: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    data_quality: Mapped[str] = mapped_column(
        String(64), default="gtfs_timetable_derived", nullable=False
    )
