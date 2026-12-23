from canopywatch.triage import fallback_triage, triage_alert
from canopywatch.pipeline import run_pipeline


def test_fallback_triage_is_deterministic():
    alert = {
        "severity": "critical",
        "score": 88.0,
        "trend_slope": -0.03,
        "ndvi_drop": 0.22,
        "persistence_months": 8,
        "recent_ndvi": 0.51,
        "baseline_ndvi": 0.76,
    }
    zone = {"name": "Northern Sierra Madre Natural Park", "province": "Isabela"}
    first = fallback_triage(alert, zone)
    second = fallback_triage(alert, zone)
    assert first == second
    assert first["engine"] == "deterministic-fallback"
    assert first["priority"] == "P1"
    assert "sample/synthetic" in first["narrative"]


def test_triage_persists_offline_report(tmp_path):
    db_path = tmp_path / "triage.db"
    run_pipeline(db_path)
    from canopywatch.db import session

    with session(db_path) as conn:
        alert_id = conn.execute(
            "SELECT alert_id FROM canopy_alerts ORDER BY score DESC LIMIT 1"
        ).fetchone()["alert_id"]
    report = triage_alert(alert_id, db_path)
    assert report["engine"] == "deterministic-fallback"
    assert report["alert_id"] == alert_id
    with session(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) AS n FROM triage_reports").fetchone()["n"]
    assert count == 1
