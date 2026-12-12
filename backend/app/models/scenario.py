"""What-if Scenario Lab ORM models."""

from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Scenario(Base):
    """Saved What-if scenario configuration."""

    __tablename__ = "scenarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scenario_name: Mapped[str] = mapped_column(String(150), nullable=False)
    line_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("metro_lines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_date: Mapped[date | None] = mapped_column("date", Date, nullable=True)
    time_period: Mapped[str] = mapped_column(String(32), nullable=False, default="full_day")
    demand_source: Mapped[str] = mapped_column(String(32), nullable=False, default="historical")
    demand_multiplier: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    available_fleet: Mapped[int] = mapped_column(Integer, nullable=False, default=24)
    train_capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=1200)
    target_load_factor: Mapped[float] = mapped_column(Float, nullable=False, default=0.75)
    min_headway: Mapped[float] = mapped_column(Float, nullable=False, default=4.0)
    max_headway: Mapped[float] = mapped_column(Float, nullable=False, default=20.0)
    operating_start_hour: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    operating_end_hour: Mapped[int] = mapped_column(Integer, nullable=False, default=23)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    results: Mapped[list["ScenarioResult"]] = relationship(
        back_populates="scenario", cascade="all, delete-orphan"
    )


class ScenarioResult(Base):
    """Optimization outcome for an executed What-if scenario."""

    __tablename__ = "scenario_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scenario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("scenarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    baseline_frequency: Mapped[float] = mapped_column(Float, nullable=False)
    optimized_frequency: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_headway: Mapped[float] = mapped_column(Float, nullable=False)
    optimized_headway: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_waiting_time: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_load_ratio: Mapped[float] = mapped_column(Float, nullable=False)
    fleet_requirement: Mapped[int] = mapped_column(Integer, nullable=False)
    feasibility_status: Mapped[str] = mapped_column(String(32), nullable=False)
    result_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    scenario: Mapped["Scenario"] = relationship(back_populates="results")
