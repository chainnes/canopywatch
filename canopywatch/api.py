"""FastAPI application for CanopyWatch."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from canopywatch import queries
from canopywatch.config import FRONTEND_DIR
from canopywatch.db import DB_PATH
from canopywatch.pipeline import ensure_ready, run_pipeline
from canopywatch.triage import triage_alert
from canopywatch.webhook import publish_digest


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_ready(DB_PATH)
    yield


app = FastAPI(
    title="CanopyWatch",
    description=(
        "GIS and remote-sensing automation platform for forest canopy health, "
        "deforestation alerts, and AI triage. Demo data are sample/synthetic."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "CanopyWatch",
        "data_label": "sample/synthetic",
    }


@app.get("/api/stats")
def stats() -> dict:
    return queries.stats(DB_PATH)


@app.get("/api/zones")
def zones(
    island_group: str | None = None,
    province: str | None = None,
) -> dict:
    return {"zones": queries.list_zones(DB_PATH, island_group, province)}


@app.get("/api/zones/{zone_id}")
def zone_detail(zone_id: str) -> dict:
    zone = queries.get_zone(zone_id, DB_PATH)
    if zone is None:
        raise HTTPException(status_code=404, detail="Zone not found")
    return zone


@app.get("/api/geojson")
def geojson(island_group: str | None = None) -> dict:
    return queries.geojson_collection(DB_PATH, island_group)


@app.get("/api/timeseries/{zone_id}")
def zone_timeseries(zone_id: str) -> dict:
    series = queries.timeseries(zone_id, DB_PATH)
    if not series:
        raise HTTPException(status_code=404, detail="Time series not found")
    return {"zone_id": zone_id, "data_label": "sample/synthetic", "observations": series}


@app.get("/api/alerts")
def alerts(
    severity: str | None = Query(default=None),
    island_group: str | None = None,
    status: str | None = None,
) -> dict:
    return {"alerts": queries.list_alerts(DB_PATH, severity, island_group, status)}


@app.get("/api/alerts/{alert_id}")
def alert_detail(alert_id: str) -> dict:
    alert = queries.get_alert(alert_id, DB_PATH)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@app.post("/api/alerts/{alert_id}/triage")
def alert_triage(alert_id: str) -> dict:
    try:
        return triage_alert(alert_id, DB_PATH)
    except KeyError:
        raise HTTPException(status_code=404, detail="Alert not found") from None


@app.get("/api/digest")
def alert_digest() -> dict:
    payload = queries.digest(DB_PATH)
    payload["webhook"] = publish_digest(payload)
    return payload


@app.post("/api/pipeline/run")
def pipeline_run() -> dict:
    result = run_pipeline(DB_PATH)
    digest_payload = queries.digest(DB_PATH)
    result["webhook"] = publish_digest(digest_payload)
    return result


if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")

    @app.get("/")
    def dashboard() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/{path:path}")
    def frontend_files(path: str) -> FileResponse:
        target = (FRONTEND_DIR / path).resolve()
        if not str(target).startswith(str(FRONTEND_DIR.resolve())):
            raise HTTPException(status_code=404, detail="Not found")
        if target.is_file():
            return FileResponse(target)
        reserved = {"docs", "redoc", "openapi.json", "docs/oauth2-redirect"}
        if path in reserved or path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        index = FRONTEND_DIR / "index.html"
        if index.exists():
            return FileResponse(index)
        raise HTTPException(status_code=404, detail="Not found")
