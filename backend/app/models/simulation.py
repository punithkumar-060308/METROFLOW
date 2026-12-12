"""Simulation session, simulated train, and simulation event ORM models."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class SimulationSession(Base):
    """Tracks a live metro operations simulation session."""

    __tablename__ = "simulation_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_name: Mapped[str] = mapped_column(String(150), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="running")
    simulation_speed: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    blocked_station_ids: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    trains: Mapped[list["SimulatedTrain"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    events: Mapped[list["SimulationEvent"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class SimulatedTrain(Base):
    """Represents a simulated metro train moving across real station coordinates."""

    __tablename__ = "simulated_trains"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("simulation_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    train_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    line_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("metro_lines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    current_station_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("stations.id", ondelete="CASCADE"), nullable=False
    )
    next_station_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("stations.id", ondelete="SET NULL"), nullable=True
    )
    direction: Mapped[str] = mapped_column(String(16), nullable=False, default="forward")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="Running")
    progress: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    dwell_remaining_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    delay_minutes: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    estimated_load: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=1200)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    session: Mapped["SimulationSession"] = relationship(back_populates="trains")


class SimulationEvent(Base):
    """Audit log of simulated operational events (delays, disruptions, state changes)."""

    __tablename__ = "simulation_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("simulation_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    train_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("simulated_trains.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    station_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("stations.id", ondelete="SET NULL"), nullable=True
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    event_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    event_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSON, nullable=False, default=dict
    )

    session: Mapped["SimulationSession"] = relationship(back_populates="events")
