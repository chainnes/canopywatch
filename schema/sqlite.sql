-- CanopyWatch local MVP schema (SQLite).
-- Production PostGIS equivalent lives in schema/supabase_postgis.sql.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    zones_processed INTEGER NOT NULL DEFAULT 0,
    alerts_created INTEGER NOT NULL DEFAULT 0,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS forest_zones (
    zone_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    island_group TEXT NOT NULL,
    province TEXT NOT NULL,
    watershed TEXT NOT NULL,
    land_cover TEXT NOT NULL,
    area_ha REAL NOT NULL,
    centroid_lon REAL NOT NULL,
    centroid_lat REAL NOT NULL,
    geojson TEXT NOT NULL,
    data_label TEXT NOT NULL DEFAULT 'sample/synthetic'
);

CREATE TABLE IF NOT EXISTS vegetation_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    zone_id TEXT NOT NULL REFERENCES forest_zones(zone_id),
    observed_on TEXT NOT NULL,
    ndvi REAL NOT NULL,
    evi REAL NOT NULL,
    cloud_fraction REAL NOT NULL DEFAULT 0,
    source TEXT NOT NULL,
    UNIQUE (zone_id, observed_on)
);

CREATE TABLE IF NOT EXISTS canopy_alerts (
    alert_id TEXT PRIMARY KEY,
    zone_id TEXT NOT NULL REFERENCES forest_zones(zone_id),
    run_id INTEGER REFERENCES pipeline_runs(id),
    detected_at TEXT NOT NULL,
    severity TEXT NOT NULL,
    score REAL NOT NULL,
    baseline_ndvi REAL NOT NULL,
    recent_ndvi REAL NOT NULL,
    ndvi_drop REAL NOT NULL,
    evi_drop REAL NOT NULL,
    persistence_months INTEGER NOT NULL,
    trend_slope REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    summary TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS triage_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_id TEXT NOT NULL REFERENCES canopy_alerts(alert_id),
    created_at TEXT NOT NULL,
    engine TEXT NOT NULL,
    priority TEXT NOT NULL,
    likely_driver TEXT NOT NULL,
    recommended_action TEXT NOT NULL,
    confidence REAL NOT NULL,
    narrative TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_obs_zone_date
    ON vegetation_observations (zone_id, observed_on);
CREATE INDEX IF NOT EXISTS idx_alerts_severity
    ON canopy_alerts (severity, detected_at);
CREATE INDEX IF NOT EXISTS idx_alerts_zone
    ON canopy_alerts (zone_id);
