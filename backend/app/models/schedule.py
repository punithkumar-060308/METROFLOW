"""TrainSchedule ORM model."""

from datetime import date

from sqlalchemy import Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TrainSchedule(Base):
    """Published GTFS or proposed optimization train schedule summary."""

    __tablename__ = "train_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    line_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("metro_lines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    service_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    service_pattern: Mapped[str] = mapped_column(String(64), nullable=False, default="weekday")
    start_time: Mapped[str] = mapped_column(String(16), nullable=False)
    end_time: Mapped[str] = mapped_column(String(16), nullable=False)
    headway_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    schedule_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="published_gtfs"
    )
    source_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True
    )
