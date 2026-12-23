"""SQLite persistence for zones, observations, alerts, and triage reports."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from canopywatch.config import DB_PATH, SCHEMA_SQLITE


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path | None = None) -> None:
    schema = SCHEMA_SQLITE.read_text(encoding="utf-8")
    with connect(db_path) as conn:
        conn.executescript(schema)
        conn.commit()


@contextmanager
def session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [{key: row[key] for key in row.keys()} for row in rows]


def zone_feature(zone: dict[str, Any], health: dict[str, Any] | None = None) -> dict[str, Any]:
    geometry = json.loads(zone["geojson"])
    properties = {
        "zone_id": zone["zone_id"],
        "name": zone["name"],
        "island_group": zone["island_group"],
        "province": zone["province"],
        "watershed": zone["watershed"],
        "land_cover": zone["land_cover"],
        "area_ha": zone["area_ha"],
        "centroid_lon": zone["centroid_lon"],
        "centroid_lat": zone["centroid_lat"],
        "data_label": zone["data_label"],
    }
    if health:
        properties.update(health)
    return {
        "type": "Feature",
        "id": zone["zone_id"],
        "properties": properties,
        "geometry": geometry,
    }
