"""Tests for Phase 4 DemandAnalysisEngine against real BMRCL ridership data."""

from datetime import date

from app.core.demand_engine import DemandAnalysisEngine, DemandFilter
from app.database import SessionLocal
from app.models import Station


def test_demand_summary_and_no_double_counting() -> None:
    with SessionLocal() as db:
        engine = DemandAnalysisEngine.from_db(db)
        summary = engine.summary_stats()
        corridors = engine.corridor_demand(db)

    assert summary["record_count"] == 95616
    assert summary["unique_stations"] == 83
    assert summary["total_entries"] > 0
    assert summary["peak_hour"] in range(0, 24)

    # Attributed corridor entries must sum to total_entries (no interchange double-counting)
    corridor_sum = sum(c["attributed_entries"] for c in corridors)
    assert abs(corridor_sum - summary["total_entries"]) <= len(corridors)


def test_demand_filters_and_weekday_weekend_split() -> None:
    with SessionLocal() as db:
        kgwa = db.query(Station).filter_by(station_code="KGWA").first()
        assert kgwa is not None

        filtered = DemandAnalysisEngine.from_db(
            db,
            DemandFilter(
                station_id=kgwa.id,
                start_date=date(2025, 8, 1),
                end_date=date(2025, 8, 18),
            ),
        )
        stats = filtered.summary_stats()
        split = filtered.weekday_vs_weekend()

    assert stats["unique_stations"] == 1
    assert split["weekday"]["days_count"] > 0
    assert split["weekend"]["days_count"] > 0
