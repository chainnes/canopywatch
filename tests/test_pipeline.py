from pathlib import Path

from canopywatch.db import session
from canopywatch.pipeline import load_timeseries, run_pipeline, score_series


def test_score_series_flags_severe_loss():
    series = load_timeseries()["series"]["ph-nsnp-sierra-madre"]
    metrics = score_series(series)
    assert metrics["severity"] == "critical"
    assert metrics["health"] == "loss"
    assert metrics["ndvi_drop"] > 0.15
    assert metrics["score"] >= 70


def test_score_series_keeps_stable_forest_healthy():
    series = load_timeseries()["series"]["ph-palawan-cleopatra"]
    metrics = score_series(series)
    assert metrics["severity"] is None
    assert metrics["health"] == "healthy"
    assert metrics["score"] < 15


def test_pipeline_writes_sqlite_alerts(tmp_path: Path):
    db_path = tmp_path / "test.db"
    result = run_pipeline(db_path)
    assert result["status"] == "completed"
    assert result["zones_processed"] == 8
    assert result["alerts_created"] >= 3
    with session(db_path) as conn:
        zones = conn.execute("SELECT COUNT(*) AS n FROM forest_zones").fetchone()["n"]
        observations = conn.execute("SELECT COUNT(*) AS n FROM vegetation_observations").fetchone()["n"]
        alerts = conn.execute("SELECT severity FROM canopy_alerts").fetchall()
    assert zones == 8
    assert observations == 8 * 35
    severities = {row["severity"] for row in alerts}
    assert "critical" in severities
    assert "medium" in severities
