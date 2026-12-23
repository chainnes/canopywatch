"""AI alert-triage assistant with an optional LLM and a deterministic fallback."""

from __future__ import annotations

import json
from typing import Any

import httpx

from canopywatch.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
from canopywatch.db import session, utc_now


def fallback_triage(alert: dict[str, Any], zone: dict[str, Any]) -> dict[str, Any]:
    severity = alert["severity"]
    slope = float(alert["trend_slope"])
    drop = float(alert["ndvi_drop"])
    persist = int(alert["persistence_months"])

    if severity == "critical":
        priority = "P1"
        action = (
            "Dispatch a field verification team within 72 hours, freeze nearby "
            "clearing permits for review, and task a fresh high-resolution scene."
        )
        confidence = 0.86
    elif severity == "high":
        priority = "P1"
        action = (
            "Schedule ranger patrol and drone or Planet-scope check this week, "
            "and compare the latest NDVI drop with road and concession layers."
        )
        confidence = 0.8
    elif severity == "medium":
        priority = "P2"
        action = (
            "Keep the zone on the weekly watch list, request a cloud-free composite, "
            "and notify the watershed council if the decline continues next month."
        )
        confidence = 0.74
    else:
        priority = "P3"
        action = (
            "Log the watch event, continue monthly NDVI/EVI monitoring, and "
            "re-score after the next two composites."
        )
        confidence = 0.7

    if slope <= -0.02 and drop >= 0.12:
        driver = "abrupt canopy clearing consistent with logging, conversion, or storm blowdown"
    elif persist >= 6 and drop >= 0.06:
        driver = "persistent canopy degradation from encroachment, drought stress, or repeated disturbance"
    elif drop >= 0.04:
        driver = "moderate vegetation decline that may mix seasonal noise with land-cover change"
    else:
        driver = "low-magnitude index change that still exceeds the watch threshold"

    narrative = (
        f"{zone['name']} in {zone['province']} triggered a {severity} canopy-loss alert "
        f"(score {alert['score']}). Recent NDVI is {alert['recent_ndvi']:.3f} versus a "
        f"baseline of {alert['baseline_ndvi']:.3f}. The deterministic triage engine "
        f"assigns {priority} because the likely driver is {driver}. {action} "
        "This assessment used sample/synthetic remote-sensing inputs."
    )
    return {
        "engine": "deterministic-fallback",
        "priority": priority,
        "likely_driver": driver,
        "recommended_action": action,
        "confidence": confidence,
        "narrative": narrative,
    }


def _llm_triage(alert: dict[str, Any], zone: dict[str, Any]) -> dict[str, Any] | None:
    if not LLM_API_KEY:
        return None
    prompt = {
        "role": "user",
        "content": (
            "You are a forest canopy alert triage assistant. Reply with JSON only, "
            "keys: priority (P1-P3), likely_driver, recommended_action, confidence "
            "(0-1), narrative. Use English. Data are sample/synthetic.\n"
            f"Zone: {json.dumps(zone)}\nAlert: {json.dumps(alert)}"
        ),
    }
    try:
        response = httpx.post(
            f"{LLM_BASE_URL.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {LLM_API_KEY}"},
            json={
                "model": LLM_MODEL,
                "temperature": 0.1,
                "messages": [
                    {
                        "role": "system",
                        "content": "Return a single JSON object and no markdown.",
                    },
                    prompt,
                ],
            },
            timeout=20.0,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        required = ["priority", "likely_driver", "recommended_action", "confidence", "narrative"]
        if not all(key in parsed for key in required):
            return None
        parsed["engine"] = f"llm:{LLM_MODEL}"
        parsed["confidence"] = float(parsed["confidence"])
        return parsed
    except Exception:
        return None


def triage_alert(alert_id: str, db_path=None) -> dict[str, Any]:
    with session(db_path) as conn:
        alert_row = conn.execute(
            "SELECT * FROM canopy_alerts WHERE alert_id = ?", (alert_id,)
        ).fetchone()
        if alert_row is None:
            raise KeyError(alert_id)
        alert = dict(alert_row)
        zone = dict(
            conn.execute(
                "SELECT * FROM forest_zones WHERE zone_id = ?", (alert["zone_id"],)
            ).fetchone()
        )
        result = _llm_triage(alert, zone) or fallback_triage(alert, zone)
        created_at = utc_now()
        conn.execute(
            """
            INSERT INTO triage_reports (
                alert_id, created_at, engine, priority, likely_driver,
                recommended_action, confidence, narrative
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                alert_id,
                created_at,
                result["engine"],
                result["priority"],
                result["likely_driver"],
                result["recommended_action"],
                result["confidence"],
                result["narrative"],
            ),
        )
        result.update({"alert_id": alert_id, "created_at": created_at, "zone_id": zone["zone_id"]})
        return result
