"""MetroLine and LineStation ORM models."""

from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MetroLine(Base):
    """Represents a Bengaluru Namma Metro corridor/line."""

    __tablename__ = "metro_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    line_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    color: Mapped[str] = mapped_column(String(16), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    line_stations: Mapped[list["LineStation"]] = relationship(
        back_populates="line", cascade="all, delete-orphan"
    )


class LineStation(Base):
    """Ordered station membership on a metro line."""

    __tablename__ = "line_stations"
    __table_args__ = (
        UniqueConstraint("line_id", "station_id", name="uq_line_station"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    line_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("metro_lines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    station_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("stations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)

    line: Mapped["MetroLine"] = relationship(back_populates="line_stations")
    station: Mapped["Station"] = relationship(back_populates="line_stations")
