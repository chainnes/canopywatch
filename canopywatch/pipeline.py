"""NDVI/EVI ingest and canopy-loss alert scoring.

Scoring is inspired by NASA ARSET vegetation-index workflows:
baseline vs recent NDVI/EVI, persistence below a canopy threshold,
and short-term trend slope. Thresholds are demo values for synthetic data.
"""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean
from typing import Any

from canopywatch.config import SAMPLE_DIR
from canopywatch.db import init_db, session, utc_now

BASELINE_MONTHS = 12
RECENT_MONTHS = 3
TREND_MONTHS = 6
PERSISTENCE_FRACTION = 0.92


def load_geojson(path: Path | None = None) -> dict[str, Any]:
    geo_path = path or (SAMPLE_DIR / "forest_zones.geojson")
    return json.loads(geo_path.read_text(encoding="utf-8"))


def load_timeseries(path: Path | None = None) -> dict[str, Any]:
    ts_path = path or (SAMPLE_DIR / "ndvi_timeseries.json")
    return json.loads(ts_path.read_text(encoding="utf-8"))


def linear_slope(values: list[float]) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    x_mean = (n - 1) / 2
    y_mean = mean(values)
    numerator = sum((i - x_mean) * (value - y_mean) for i, value in enumerate(values))
    denominator = sum((i - x_mean) ** 2 for i in range(n))
    if denominator == 0:
        return 0.0
    return numerator / denominator


def persistence_months(ndvi: list[float], baseline: float) -> int:
    threshold = baseline * PERSISTENCE_FRACTION
    longest = 0
    current = 0
    for value in ndvi:
        if value < threshold:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    return longest


def severity_from_score(score: float) -> str | None:
    if score >= 70:
        return "critical"
    if score >= 50:
        return "high"
    if score >= 30:
        return "medium"
    if score >= 15:
        return "low"
    return None


def score_series(observations: list[dict[str, Any]]) -> dict[str, Any]:
    if len(observations) < BASELINE_MONTHS + RECENT_MONTHS:
        raise ValueError("Need at least 15 monthly observations to score canopy change.")

    ndvi = [float(item["ndvi"]) for item in observations]
    evi = [float(item["evi"]) for item in observations]
    baseline_ndvi = mean(ndvi[:BASELINE_MONTHS])
    recent_ndvi = mean(ndvi[-RECENT_MONTHS:])
    baseline_evi = mean(evi[:BASELINE_MONTHS])
    recent_evi = mean(evi[-RECENT_MONTHS:])
    ndvi_drop = baseline_ndvi - recent_ndvi
    evi_drop = baseline_evi - recent_evi
    pct_drop = ndvi_drop / baseline_ndvi if baseline_ndvi else 0.0
    persist = persistence_months(ndvi, baseline_ndvi)
    slope = linear_slope(ndvi[-TREND_MONTHS:])

    score = 0.0
    score += min(40.0, max(0.0, pct_drop * 200.0))
    score += min(25.0, max(0.0, evi_drop * 160.0))
    score += min(20.0, persist * 2.5)
    score += min(15.0, max(0.0, -slope * 220.0))
    score = round(min(100.0, score), 2)

    severity = severity_from_score(score)
    health = "healthy"
    if severity in {"critical", "high"}:
        health = "loss"
    elif severity in {"medium", "low"}:
        health = "watch"

    return {
        "baseline_ndvi": round(baseline_ndvi, 4),
        "recent_ndvi": round(recent_ndvi, 4),
        "baseline_evi": round(baseline_evi, 4),
        "recent_evi": round(recent_evi, 4),
        "ndvi_drop": round(ndvi_drop, 4),
        "evi_drop": round(evi_drop, 4),
        "pct_drop": round(pct_drop, 4),
        "persistence_months": persist,
        "trend_slope": round(slope, 5),
        "score": score,
        "severity": severity,
        "health": health,
        "latest_ndvi": ndvi[-1],
        "latest_evi": evi[-1],
        "latest_observed_on": observations[-1]["observed_on"],
    }


def alert_summary(zone_name: str, metrics: dict[str, Any]) -> str:
    drop_pct = abs(metrics["pct_drop"]) * 100
    direction = "declined" if metrics["ndvi_drop"] > 0 else "held"
    return (
        f"{zone_name}: NDVI {direction} {drop_pct:.1f}% versus the 12-month baseline "
        f"(recent {metrics['recent_ndvi']:.3f} vs baseline {metrics['baseline_ndvi']:.3f}). "
        f"Canopy-loss score {metrics['score']:.1f} ({metrics['severity']})."
    )


def ingest_sample_data(conn, geojson: dict[str, Any], timeseries: dict[str, Any]) -> int:
    conn.execute("DELETE FROM triage_reports")
    conn.execute("DELETE FROM canopy_alerts")
    conn.execute("DELETE FROM vegetation_observations")
    conn.execute("DELETE FROM forest_zones")

    for feature in geojson["features"]:
        props = feature["properties"]
        conn.execute(
            """
            INSERT INTO forest_zones (
                zone_id, name, island_group, province, watershed, land_cover,
                area_ha, centroid_lon, centroid_lat, geojson, data_label
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                props["zone_id"],
                props["name"],
                props["island_group"],
                props["province"],
                props["watershed"],
                props["land_cover"],
                props["area_ha"],
                props["centroid_lon"],
                props["centroid_lat"],
                json.dumps(feature["geometry"]),
                props.get("data_label", "sample/synthetic"),
            ),
        )
        for obs in timeseries["series"][props["zone_id"]]:
            conn.execute(
                """
                INSERT INTO vegetation_observations (
                    zone_id, observed_on, ndvi, evi, cloud_fraction, source
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    props["zone_id"],
                    obs["observed_on"],
                    obs["ndvi"],
                    obs["evi"],
                    obs.get("cloud_fraction", 0),
                    obs.get("source", "sample/synthetic"),
                ),
            )
    return len(geojson["features"])


def run_pipeline(db_path: Path | None = None) -> dict[str, Any]:
    init_db(db_path)
    geojson = load_geojson()
    timeseries = load_timeseries()
    started = utc_now()

    with session(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO pipeline_runs (started_at, status, notes) VALUES (?, ?, ?)",
            (started, "running", "sample/synthetic ingest and canopy-loss scoring"),
        )
        run_id = cursor.lastrowid
        zones_processed = ingest_sample_data(conn, geojson, timeseries)
        alerts_created = 0
        zone_rows = conn.execute("SELECT zone_id, name FROM forest_zones").fetchall()
        detected_at = utc_now()

        for zone in zone_rows:
            obs_rows = conn.execute(
                """
                SELECT observed_on, ndvi, evi, cloud_fraction, source
                FROM vegetation_observations
                WHERE zone_id = ?
                ORDER BY observed_on
                """,
                (zone["zone_id"],),
            ).fetchall()
            observations = [dict(row) for row in obs_rows]
            metrics = score_series(observations)
            if not metrics["severity"]:
                continue
            alert_id = f"alert-{zone['zone_id']}-{metrics['latest_observed_on']}"
            conn.execute(
                """
                INSERT INTO canopy_alerts (
                    alert_id, zone_id, run_id, detected_at, severity, score,
                    baseline_ndvi, recent_ndvi, ndvi_drop, evi_drop,
                    persistence_months, trend_slope, status, summary
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    alert_id,
                    zone["zone_id"],
                    run_id,
                    detected_at,
                    metrics["severity"],
                    metrics["score"],
                    metrics["baseline_ndvi"],
                    metrics["recent_ndvi"],
                    metrics["ndvi_drop"],
                    metrics["evi_drop"],
                    metrics["persistence_months"],
                    metrics["trend_slope"],
                    "open",
                    alert_summary(zone["name"], metrics),
                ),
            )
            alerts_created += 1

        finished = utc_now()
        conn.execute(
            """
            UPDATE pipeline_runs
            SET finished_at = ?, status = ?, zones_processed = ?, alerts_created = ?
            WHERE id = ?
            """,
            (finished, "completed", zones_processed, alerts_created, run_id),
        )

    return {
        "run_id": run_id,
        "status": "completed",
        "zones_processed": zones_processed,
        "alerts_created": alerts_created,
        "started_at": started,
        "finished_at": finished,
        "data_label": "sample/synthetic",
    }


def ensure_ready(db_path: Path | None = None) -> None:
    init_db(db_path)
    with session(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) AS n FROM forest_zones").fetchone()["n"]
    if count == 0:
        run_pipeline(db_path)
