# CanopyWatch

CanopyWatch is a GIS and remote-sensing automation MVP for monitoring forest canopy health and detecting deforestation or land-cover change. The workflow is inspired by NASA ARSET vegetation-index practice: ingest NDVI/EVI time series and forest-zone GeoJSON, score canopy-loss alerts, store events, triage them with an AI assistant, and inspect the result on an interactive web map.

The repository ships **sample/synthetic Philippine forest watershed data**. The platform runs with zero spend and no API keys.

## Architecture

```
Sample GeoJSON + NDVI/EVI series
            |
            v
   Python scoring pipeline
   (baseline vs recent NDVI/EVI,
    persistence, trend slope)
            |
            v
     SQLite event store  ---- optional n8n webhook
            |
            +---- FastAPI JSON API
            |
            +---- AI triage assistant
            |     (OpenAI-compatible LLM if a key is set,
            |      otherwise a deterministic offline fallback)
            |
            v
 HTML + vanilla JS dashboard
 Leaflet map, zone filters,
 time-series charts, alert digest
```

| Layer | Role |
| --- | --- |
| `data/sample/` | Clearly labeled sample/synthetic GeoJSON and monthly NDVI/EVI series |
| `canopywatch/pipeline.py` | Ingest, change scoring, alert creation |
| `canopywatch/db.py` + `schema/sqlite.sql` | Local SQLite store |
| `schema/supabase_postgis.sql` | Production PostGIS schema for Supabase |
| `canopywatch/triage.py` | LLM triage with offline fallback |
| `canopywatch/api.py` | FastAPI backend and local dashboard host |
| `frontend/` | Cloudflare Pages compatible static dashboard |

### Alert scoring

For each zone the pipeline:

1. Computes a 12-month NDVI/EVI baseline and a 3-month recent mean.
2. Measures NDVI drop, EVI drop, months persisting below 92% of baseline, and the 6-month trend slope.
3. Combines those signals into a 0-100 canopy-loss score.
4. Opens an alert at low, medium, high, or critical severity.

These thresholds are demo values for the synthetic series.

## Quickstart

Python 3.12+ is required.

```bash
python3 -m pip install -r requirements.txt
python3 scripts/generate_sample_data.py
python3 -m pytest
python3 -m canopywatch.main
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

The first startup loads the sample data into `data/canopywatch.db` if the database is empty.

Useful endpoints:

- `GET /api/health`
- `GET /api/geojson`
- `GET /api/zones`
- `GET /api/timeseries/{zone_id}`
- `GET /api/alerts`
- `GET /api/digest`
- `POST /api/alerts/{alert_id}/triage`
- `POST /api/pipeline/run`

## Dashboard

The dashboard is plain HTML, CSS, and JavaScript with Leaflet. It supports:

- Interactive map of sample forest zones colored by canopy health
- Filters for island group, canopy status, severity, and search
- NDVI/EVI time-series chart for the selected zone
- Alert digest and per-alert AI triage

When the FastAPI backend is unavailable, the dashboard falls back to the static sample files in `frontend/data/` so the map still renders.

## Cloudflare Pages

The `frontend/` directory is a static site.

- Build command: `exit 0`
- Build output directory: `frontend`

`wrangler.toml` sets `pages_build_output_dir = "./frontend"`.

If the API is hosted separately, open the Pages URL with `?api=https://your-api.example` or set `window.CANOPYWATCH_API` before `js/app.js`.

## Supabase PostGIS

Apply `schema/supabase_postgis.sql` in the Supabase SQL editor after enabling PostGIS. The schema stores zones as `geometry(MultiPolygon, 4326)` with a GiST index, plus observations, alerts, and triage reports. The local MVP continues to use SQLite.

## Optional integrations

Copy `.env.example` to `.env` if you want extras. None of these are required.

| Variable | Purpose |
| --- | --- |
| `CANOPYWATCH_LLM_API_KEY` or `OPENAI_API_KEY` | Enable live LLM triage |
| `CANOPYWATCH_LLM_BASE_URL` | OpenAI-compatible API base URL |
| `N8N_WEBHOOK_URL` | POST alert digests to n8n |

If the LLM call fails or no key is present, triage uses the deterministic offline engine.

## Sample data disclaimer

`data/sample/` and `frontend/data/` contain **sample/synthetic** Philippine forest watershed polygons and NDVI/EVI time series. They are not official DENR, NAMRIA, NASA, USGS, or Copernicus products, and they are not field measurements. Use them only to run and test the MVP.

Regenerate them with `python3 scripts/generate_sample_data.py`.

## Tests

```bash
python3 -m pytest
```

The suite covers sample-data labels, scoring, SQLite pipeline writes, API routes, offline triage, and the Supabase PostGIS schema.

---

## Portfolio summary

**CanopyWatch** is listed on [charlenecordero.com/portfolio](https://charlenecordero.com/portfolio) under **GIS & Remote Sensing**.

Urban heat and canopy explorer. Compare green cover with heat pockets in any city or barangay.

- **Portfolio status:** Concept
- **Live demo:** None published yet
- **Portfolio tags:** GIS / Remote Sensing, Canopy, Urban heat
- **Note:** The portfolio lists this project as a concept. Any code in this repository is an early prototype or related groundwork, not a finished product.

## Features

- Forest and canopy monitoring from sample satellite-style data
- Alert scoring and triage
- Dashboard map

## Tech stack

- GIS / Remote Sensing
- Canopy
- Urban heat

## Usage

1. Run the pipeline on the sample data.
2. Open the dashboard to explore zones and alerts.

## Project structure

Top-level files and folders:

```
.env.example
.gitignore
README.md
canopywatch/
data/
frontend/
pytest.ini
requirements.txt
schema/
scripts/
tests/
wrangler.toml
```

## Roadmap

- Urban heat and canopy comparison for cities and barangays, as described on the portfolio
- Public demo deployment

## License

No license file is included yet. Until one is added, all rights are reserved by the author. Ask before reusing the code or content.

## Author

Charlene Cordero — [charlenecordero.com](https://charlenecordero.com) · [Portfolio](https://charlenecordero.com/portfolio) · GitHub [@chainnes](https://github.com/chainnes)
