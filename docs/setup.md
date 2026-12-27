# Setup and hosting

[Back to the README](../README.md) · [Türkçe](kurulum.md)

## Requirements

- Python 3.12
- To analyse your own areas, a [Sentinel Hub](https://www.sentinel-hub.com/) account with
  an OAuth client

## Setup

```bash
git clone https://github.com/sebnembasak/TerraScope.git
cd TerraScope
make install            # creates .venv and installs runtime + dev dependencies
cp .env.example .env    # then fill in SH_CLIENT_ID and SH_CLIENT_SECRET
make run                # http://127.0.0.1:5000
```

Without `make`:

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pip install --no-deps -e .
flask --app terrascope.wsgi run --debug
```

## Configuration

| Variable | Required | Description |
|---|---|---|
| `SH_CLIENT_ID`, `SH_CLIENT_SECRET` | no | OAuth client used for visitors without their own. Leave both out to require one from each visitor |
| `SH_INSTANCE_ID` | no | Only needed for OGC services |
| `TERRASCOPE_ENV` | no | `development` (default), `testing` or `production` |
| `TERRASCOPE_SECRET_KEY` | in production | Flask secret key |
| `TERRASCOPE_LOG_LEVEL` | no | Overrides the profile's log level |
| `TERRASCOPE_CORS_ORIGINS` | no | Comma-separated origins allowed to call the API |
| `TERRASCOPE_CACHE_DIR` | no | Raster cache directory (default `.cache/rasters`) |
| `TERRASCOPE_CACHE_MAX_MB` | no | Raster cache size limit in MB (default 512, `0` disables it) |
| `TERRASCOPE_RATE_LIMIT` | no | Analyses per visitor address (`10 per minute; 60 per hour` in production, off elsewhere, `0` disables it) |
| `TERRASCOPE_DAILY_UNITS` | no | Estimated Sentinel Hub processing units spent per UTC day (1000 in production, off elsewhere, `0` disables it) |
| `TERRASCOPE_MAX_ANALYSES` | no | Analyses that run at the same time (2 in production, no limit elsewhere, `0` disables it). Each can need about 200 MB of memory |
| `TERRASCOPE_PROXY_COUNT` | no | Trusted reverse proxies in front of the application (default 0) |

Rasters are cached on disk, so repeating an analysis sends no new Sentinel Hub request. Results for
windows that ended within the last 10 days expire after 6 hours, because new scenes may still arrive.

## Credentials and examples

Visitors can enter their own Sentinel Hub OAuth client with the key button. The page `/api-key` explains
step by step how to get one: Sentinel Hub offers a [30-day trial](https://insights.planet.com/sign-up/) that
asks for no payment details. The browser keeps the client until the tab is closed and sends it with each analysis. The server uses it for that
request only and neither stores nor logs it. Every analysis page also has a ready-made example that runs
the same code on recorded imagery and needs no credentials. `python tools/record_samples.py` records it again.

## Production

```bash
docker build -t terrascope .
docker run --rm -p 8080:8080 -e TERRASCOPE_SECRET_KEY=... terrascope
```

Started like this, visitors need their own credentials. Add `SH_CLIENT_ID` and `SH_CLIENT_SECRET` to pay for
their analyses from your account, up to `TERRASCOPE_DAILY_UNITS`. Serve the application over HTTPS only.

The container runs a single gunicorn worker with eight threads. The visitor and unit limits are counted in its memory:
they restart with the container and apply to each instance separately, so run only one. An analysis that finds
no free slot waits up to 30 seconds and is then refused with 503. Behind a reverse
proxy set `TERRASCOPE_PROXY_COUNT`, otherwise all visitors share one address and one limit.

`GET /health` returns `{"status": "ok"}` for liveness checks.

## Free hosting on Render

`render.yaml` describes the service for the free plan of [Render](https://render.com/). In the Render dashboard
choose **New > Blueprint** and select the repository. The secret key is generated and one analysis runs at a
time, which fits in the 512 MB of the plan. No Sentinel Hub credentials are configured, so visitors use the
examples or their own.

A free service stops after 15 minutes without a visitor. The next visit starts it again, which can take about a
minute.

## Project layout

The application is the `terrascope` package in `src/terrascope/`:

- **`routes/`**: pages and analysis endpoints. Each analysis is one registration in
  `routes/analyses.py`. Request bodies are validated with Pydantic
  (`routes/schemas.py`). Every error is returned as `{"error", "code", "details?"}` and stack
  traces never leave the server (`routes/error_handlers.py`).
- **`services/`**: analysis logic. Services raise domain errors (`utils/errors.py`) such as
  `NoDataError` (HTTP 422) instead of returning ad-hoc error payloads.
- **`core/`**: imagery interface and its Sentinel Hub client, raster cache and area geometry.
- **`exports/`**: PDF reports and GeoTIFF maps, made from the same results as the page.
- **`evalscripts/`**: Sentinel Hub evalscripts as `.js` files. Adding `imagery/<mode>.js` registers a new
  view.
- **`config/`**: environment profiles (`development`, `testing`, `production`), crop calendars and index
  thresholds with their sources.

## Development

```bash
make check      # ruff lint + format check, mypy, pytest
make format     # apply ruff formatting
pre-commit install
```

Tests do not call Sentinel Hub. External requests are replaced with fakes. CI runs the same
checks on every push and pull request.

## Data in the repository

Apart from the small recordings behind the examples (modified Copernicus Sentinel data, about 0.5 MB), the
repository holds no datasets and no trained models. Imagery is fetched on demand from Sentinel Hub,
and anomaly detection fits its scikit-learn estimators on the requested area.

The pictures and charts of the home page and the guide are measurements too. `tools/render_home_images.py` and
`tools/render_guide_figures.py` make them again.
