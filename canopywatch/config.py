"""Runtime configuration. All secrets are optional; the MVP runs offline."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT / "data" / "sample"
FRONTEND_DIR = ROOT / "frontend"
SCHEMA_SQLITE = ROOT / "schema" / "sqlite.sql"

DB_PATH = Path(os.environ.get("CANOPYWATCH_DB", ROOT / "data" / "canopywatch.db"))
LLM_API_KEY = os.environ.get("CANOPYWATCH_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY")
LLM_BASE_URL = os.environ.get("CANOPYWATCH_LLM_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = os.environ.get("CANOPYWATCH_LLM_MODEL", "gpt-4o-mini")
N8N_WEBHOOK_URL = os.environ.get("N8N_WEBHOOK_URL", "")
HOST = os.environ.get("CANOPYWATCH_HOST", "0.0.0.0")
PORT = int(os.environ.get("CANOPYWATCH_PORT", "8000"))
