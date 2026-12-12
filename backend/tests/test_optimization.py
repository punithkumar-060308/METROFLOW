"""Tests for Phase 7 FrequencyOptimizer and Phase 8 ScheduleOptimizer."""

from app.core.frequency_optimizer import FrequencyOptimizationConfig, FrequencyOptimizer
from app.core.schedule_optimizer import ScheduleConfig, ScheduleOptimizer
from app.database import SessionLocal
from app.models import MetroLine, OptimizationResult, OptimizationRun


def test_frequency_optimizer_and_persistence() -> None:
    with SessionLocal() as db:
        purple = db.query(MetroLine).filter_by(line_code="PURPLE").first()
        assert purple is not None

        cfg = FrequencyOptimizationConfig(
            line_id=purple.id,
            scenario_name="Pytest Purple Line Optimization",
            train_capacity=1200,
            target_load_factor=0.75,
            max_available_trains=20,
            min_headway_minutes=4.0,
            max_headway_minutes=20.0,
        )
        res = FrequencyOptimizer().optimize(db, cfg, persist=True)

        assert res["run_id"] is not None
        assert len(res["hourly_recommendations"]) == 19  # 05:00 to 23:00
        for rec in res["hourly_recommendations"]:
            assert 3 <= rec["recommended_trains_per_hour"] <= 15
            assert 4.0 <= rec["recommended_headway_minutes"] <= 20.0
            assert rec["explanation"]

        # Verify persisted in DB
        run = db.query(OptimizationRun).filter_by(id=res["run_id"]).first()
        assert run is not None
        results_count = db.query(OptimizationResult).filter_by(run_id=run.id).count()
        assert results_count == 19


def test_schedule_optimizer_respects_headway_and_fleet() -> None:
    targets = {h: (10 if 8 <= h <= 10 else 4) for h in range(5, 24)}
    cfg = ScheduleConfig(
        slot_duration_minutes=5,
        min_headway_minutes=5,
        max_headway_minutes=20,
        max_available_trains=18,
        round_trip_minutes=90,
    )
    res = ScheduleOptimizer().optimize(targets, cfg)
    assert res["status"] == "completed"
    assert res["total_departures"] > 50
    assert res["realized_min_headway_minutes"] >= 5
    assert res["realized_max_headway_minutes"] <= 20
