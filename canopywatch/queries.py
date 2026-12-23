"""Read models for the API and dashboard."""

from __future__ import annotations

import json
from typing import Any

from canopywatch.db import row_to_dict, rows_to_dicts, session, zone_feature
from canopywatch.pipeline import score_series


def list_zones(db_path=None, island_group: str | None = None, province: str | None = None) -> list[dict[str, Any]]:
    sql = "SELECT * FROM forest_zones WHERE 1=1"
    params: list[Any] = []
    if island_group:
        sql += " AND island_group = ?"
        params.append(island_group)
    if province:
        sql += " AND province = ?"
        params.append(province)
    sql += " ORDER BY island_group, name"
    with session(db_path) as conn:
        zones = rows_to_dicts(conn.execute(sql, params).fetchall())
        results = []
        for zone in zones:
            metrics = _zone_metrics(conn, zone["zone_id"])
            zone.pop("geojson", None)
            zone.update(metrics)
            results.append(zone)
        return results


def get_zone(zone_id: str, db_path=None) -> dict[str, Any] | None:
    with session(db_path) as conn:
        zone = row_to_dict(conn.execute("SELECT * FROM forest_zones WHERE zone_id = ?", (zone_id,)).fetchone())
        if zone is None:
            return None
        metrics = _zone_metrics(conn, zone_id)
        observations = rows_to_dicts(
            conn.execute(
                """
                SELECT observed_on, ndvi, evi, cloud_fraction, source
                FROM vegetation_observations
                WHERE zone_id = ?
                ORDER BY observed_on
                """,
                (zone_id,),
            ).fetchall()
        )
        alerts = rows_to_dicts(
            conn.execute(
                "SELECT * FROM canopy_alerts WHERE zone_id = ? ORDER BY detected_at DESC",
                (zone_id,),
            ).fetchall()
        )
        geometry = json.loads(zone.pop("geojson"))
        zone.update(metrics)
        zone["geometry"] = geometry
        zone["observations"] = observations
        zone["alerts"] = alerts
        return zone


def geojson_collection(db_path=None, island_group: str | None = None) -> dict[str, Any]:
    sql = "SELECT * FROM forest_zones"
    params: list[Any] = []
    if island_group:
        sql += " WHERE island_group = ?"
        params.append(island_group)
    features = []
    with session(db_path) as conn:
        for row in conn.execute(sql, params).fetchall():
            zone = dict(row)
            metrics = _zone_metrics(conn, zone["zone_id"])
            features.append(zone_feature(zone, metrics))
    return {
        "type": "FeatureCollection",
        "data_label": "sample/synthetic",
        "features": features,
    }


def list_alerts(
    db_path=None,
    severity: str | None = None,
    island_group: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    sql = """
        SELECT a.*, z.name AS zone_name, z.province, z.island_group, z.watershed
        FROM canopy_alerts a
        JOIN forest_zones z ON z.zone_id = a.zone_id
        WHERE 1=1
    """
    params: list[Any] = []
    if severity:
        sql += " AND a.severity = ?"
        params.append(severity)
    if island_group:
        sql += " AND z.island_group = ?"
        params.append(island_group)
    if status:
        sql += " AND a.status = ?"
        params.append(status)
    sql += " ORDER BY a.score DESC, a.detected_at DESC"
    with session(db_path) as conn:
        return rows_to_dicts(conn.execute(sql, params).fetchall())


def get_alert(alert_id: str, db_path=None) -> dict[str, Any] | None:
    with session(db_path) as conn:
        alert = row_to_dict(
            conn.execute(
                """
                SELECT a.*, z.name AS zone_name, z.province, z.island_group, z.watershed, z.land_cover
                FROM canopy_alerts a
                JOIN forest_zones z ON z.zone_id = a.zone_id
                WHERE a.alert_id = ?
                """,
                (alert_id,),
            ).fetchone()
        )
        if alert is None:
            return None
        alert["triage_reports"] = rows_to_dicts(
            conn.execute(
                "SELECT * FROM triage_reports WHERE alert_id = ? ORDER BY created_at DESC",
                (alert_id,),
            ).fetchall()
        )
        return alert


def digest(db_path=None) -> dict[str, Any]:
    alerts = list_alerts(db_path)
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for alert in alerts:
        counts[alert["severity"]] = counts.get(alert["severity"], 0) + 1
    top = alerts[:5]
    headline = "No canopy-loss alerts in the current sample run."
    if top:
        headline = (
            f"{len(alerts)} canopy-loss alerts across Philippine sample watersheds. "
            f"Highest score: {top[0]['zone_name']} ({top[0]['severity']}, {top[0]['score']})."
        )
    return {
        "generated_from": "sample/synthetic",
        "headline": headline,
        "counts": counts,
        "open_alerts": len(alerts),
        "top_alerts": top,
    }


def stats(db_path=None) -> dict[str, Any]:
    with session(db_path) as conn:
        zones = conn.execute("SELECT COUNT(*) AS n FROM forest_zones").fetchone()["n"]
        observations = conn.execute("SELECT COUNT(*) AS n FROM vegetation_observations").fetchone()["n"]
        alerts = conn.execute("SELECT COUNT(*) AS n FROM canopy_alerts").fetchone()["n"]
        last_run = row_to_dict(
            conn.execute("SELECT * FROM pipeline_runs ORDER BY id DESC LIMIT 1").fetchone()
        )
        health_rows = conn.execute("SELECT zone_id FROM forest_zones").fetchall()
        health = {"healthy": 0, "watch": 0, "loss": 0}
        for row in health_rows:
            metrics = _zone_metrics(conn, row["zone_id"])
            health[metrics["health"]] = health.get(metrics["health"], 0) + 1
    return {
        "zones": zones,
        "observations": observations,
        "alerts": alerts,
        "health": health,
        "last_run": last_run,
        "data_label": "sample/synthetic",
    }


def timeseries(zone_id: str, db_path=None) -> list[dict[str, Any]]:
    with session(db_path) as conn:
        return rows_to_dicts(
            conn.execute(
                """
                SELECT observed_on, ndvi, evi, cloud_fraction, source
                FROM vegetation_observations
                WHERE zone_id = ?
                ORDER BY observed_on
                """,
                (zone_id,),
            ).fetchall()
        )


def _zone_metrics(conn, zone_id: str) -> dict[str, Any]:
    observations = rows_to_dicts(
        conn.execute(
            """
            SELECT observed_on, ndvi, evi
            FROM vegetation_observations
            WHERE zone_id = ?
            ORDER BY observed_on
            """,
            (zone_id,),
        ).fetchall()
    )
    metrics = score_series(observations)
    return {
        "baseline_ndvi": metrics["baseline_ndvi"],
        "recent_ndvi": metrics["recent_ndvi"],
        "ndvi_drop": metrics["ndvi_drop"],
        "score": metrics["score"],
        "severity": metrics["severity"],
        "health": metrics["health"],
        "latest_ndvi": metrics["latest_ndvi"],
        "latest_evi": metrics["latest_evi"],
        "latest_observed_on": metrics["latest_observed_on"],
        "persistence_months": metrics["persistence_months"],
        "trend_slope": metrics["trend_slope"],
    }
