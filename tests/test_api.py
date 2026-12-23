def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["data_label"] == "sample/synthetic"


def test_dashboard_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "CanopyWatch" in response.text
    assert "Sample / synthetic data" in response.text


def test_zones_geojson_and_filters(client):
    zones = client.get("/api/zones").json()["zones"]
    assert len(zones) == 8
    luzon = client.get("/api/zones", params={"island_group": "Luzon"}).json()["zones"]
    assert luzon
    assert all(zone["island_group"] == "Luzon" for zone in luzon)

    geojson = client.get("/api/geojson").json()
    assert geojson["type"] == "FeatureCollection"
    assert len(geojson["features"]) == 8
    assert "health" in geojson["features"][0]["properties"]


def test_timeseries_alerts_digest_and_triage(client):
    series = client.get("/api/timeseries/ph-mt-kitanglad").json()
    assert len(series["observations"]) == 35

    alerts = client.get("/api/alerts").json()["alerts"]
    assert alerts
    critical = client.get("/api/alerts", params={"severity": "critical"}).json()["alerts"]
    assert critical
    assert all(alert["severity"] == "critical" for alert in critical)

    digest = client.get("/api/digest").json()
    assert digest["open_alerts"] == len(alerts)
    assert "sample/synthetic" in digest["generated_from"]
    assert digest["webhook"]["delivered"] is False

    alert_id = critical[0]["alert_id"]
    detail = client.get(f"/api/alerts/{alert_id}").json()
    assert detail["zone_id"]

    triage = client.post(f"/api/alerts/{alert_id}/triage").json()
    assert triage["engine"] == "deterministic-fallback"
    assert triage["priority"] in {"P1", "P2", "P3"}


def test_pipeline_rerun(client):
    response = client.post("/api/pipeline/run")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["alerts_created"] >= 3


def test_missing_zone_returns_404(client):
    assert client.get("/api/zones/does-not-exist").status_code == 404
    assert client.get("/api/alerts/missing-alert").status_code == 404
