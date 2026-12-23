import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_sample_geojson_is_labeled_and_valid():
    payload = json.loads((ROOT / "data" / "sample" / "forest_zones.geojson").read_text(encoding="utf-8"))
    assert payload["type"] == "FeatureCollection"
    assert payload["data_label"] == "sample/synthetic"
    assert "SAMPLE/SYNTHETIC" in payload["disclaimer"]
    assert len(payload["features"]) >= 6
    for feature in payload["features"]:
        assert feature["geometry"]["type"] == "Polygon"
        ring = feature["geometry"]["coordinates"][0]
        assert ring[0] == ring[-1]
        props = feature["properties"]
        assert props["data_label"] == "sample/synthetic"
        lon, lat = props["centroid_lon"], props["centroid_lat"]
        assert 116 <= lon <= 127
        assert 5 <= lat <= 19


def test_sample_timeseries_covers_each_zone():
    geo = json.loads((ROOT / "data" / "sample" / "forest_zones.geojson").read_text(encoding="utf-8"))
    series = json.loads((ROOT / "data" / "sample" / "ndvi_timeseries.json").read_text(encoding="utf-8"))
    assert series["data_label"] == "sample/synthetic"
    zone_ids = {feature["properties"]["zone_id"] for feature in geo["features"]}
    assert zone_ids == set(series["series"])
    for zone_id, observations in series["series"].items():
        assert len(observations) >= 24
        for item in observations:
            assert -1 <= item["ndvi"] <= 1
            assert -1 <= item["evi"] <= 1
            assert item["source"].startswith("synthetic")
