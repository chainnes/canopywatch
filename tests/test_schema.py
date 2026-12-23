from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_supabase_schema_is_postgis_ready():
    sql = (ROOT / "schema" / "supabase_postgis.sql").read_text(encoding="utf-8").lower()
    assert "create extension if not exists postgis" in sql
    assert "geometry(multipolygon, 4326)" in sql
    assert "using gist (geom)" in sql
    assert "forest_zones" in sql
    assert "canopy_alerts" in sql
    assert "vegetation_observations" in sql
    assert "sample/synthetic" in sql
