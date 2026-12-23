"""Optional n8n webhook publisher. No-ops when N8N_WEBHOOK_URL is unset."""

from __future__ import annotations

from typing import Any

import httpx

from canopywatch.config import N8N_WEBHOOK_URL


def publish_digest(payload: dict[str, Any]) -> dict[str, Any]:
    if not N8N_WEBHOOK_URL:
        return {"delivered": False, "reason": "N8N_WEBHOOK_URL is not set"}
    try:
        response = httpx.post(N8N_WEBHOOK_URL, json=payload, timeout=10.0)
        return {
            "delivered": response.is_success,
            "status_code": response.status_code,
        }
    except Exception as exc:
        return {"delivered": False, "reason": str(exc)}
