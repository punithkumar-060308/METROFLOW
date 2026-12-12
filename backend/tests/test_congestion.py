"""Tests for Phase 6 CongestionAnalyzer engine."""

from app.core.congestion import CongestionAnalyzer, CongestionConfig
from app.database import SessionLocal


def test_congestion_classification_thresholds() -> None:
    analyzer = CongestionAnalyzer(CongestionConfig())
    assert analyzer.classify_load_ratio(0.20) == "Low"
    assert analyzer.classify_load_ratio(0.60) == "Moderate"
    assert analyzer.classify_load_ratio(0.82) == "High"
    assert analyzer.classify_load_ratio(0.95) == "Critical"


def test_congestion_analyzer_runs_on_db() -> None:
    with SessionLocal() as db:
        result = CongestionAnalyzer().analyze(db)

    assert "prototype estimates" in result["disclaimer"]
    assert len(result["station_congestion"]) > 0
    assert len(result["segment_loads"]) > 0
    assert len(result["heatmap"]) > 0
    assert all(s["is_estimated"] is True for s in result["station_congestion"])
