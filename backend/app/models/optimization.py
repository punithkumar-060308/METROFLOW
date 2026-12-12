"""OptimizationRun and OptimizationResult ORM models."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class OptimizationRun(Base):
    """Metadata and configuration for a frequency or schedule optimization run."""

    __tablename__ = "optimization_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scenario_name: Mapped[str] = mapped_column(String(150), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    objective_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    configuration: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    results: Mapped[list["OptimizationResult"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class OptimizationResult(Base):
    """Per-line, per-timeslot recommended train frequency and headway."""

    __tablename__ = "optimization_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    run_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("optimization_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    line_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("metro_lines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    time_slot: Mapped[str] = mapped_column(String(32), nullable=False)
    recommended_trains_per_hour: Mapped[int] = mapped_column(Integer, nullable=False)
    recommended_headway: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_waiting_time: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_load_ratio: Mapped[float] = mapped_column(Float, nullable=False)

    run: Mapped["OptimizationRun"] = relationship(back_populates="results")
