# <img src="src/terrascope/static/images/logo.svg" alt="" width="36"> TerraScope

[![CI](https://github.com/sebnembasak/TerraScope/actions/workflows/ci.yml/badge.svg)](https://github.com/sebnembasak/TerraScope/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

**See from satellite where a field differs, and by how much.**
Draw an area on the map and TerraScope measures its plant cover, chlorophyll, water content and changes
from Sentinel-2 imagery. Every analysis has a ready-made example that needs no account.

**[Open the live site](https://terrascope-9ys6.onrender.com/)** (the first visit can take about a minute) · [Türkçe README](README.tr.md)

![Home page with the same fields in true colour and as an NDVI map](docs/images/home.jpg)

---

## Features

| Analysis | What it does | Indices / method |
|---|---|---|
| **Imagery viewer** | True colour, false colour, SWIR and index visualisations for any date range | Evalscript per mode |
| **Seasonal development** | Time series, distribution and trend of the plant cover | NDVI, EVI, max NDVI, marked declines, trend since the seasonal peak or low |
| **Change detection** | Compares two periods and marks the largest declines | ΔNDVI with a fixed limit stated in the report (K-Means / Isolation Forest optional) |
| **Chlorophyll** | Differences in canopy chlorophyll within a field | NDRE |
| **Moisture** | Canopy water content and the places that differ most from the rest of the field | NDMI, Isolation Forest |
| **Vegetation stress** | Places whose chlorophyll or water lags behind the field's best plants | NDRE and MSI relative to the field's 95th percentile |
| **Parcel analysis** | Index means of a wheat, maize, sunflower or cotton parcel, with notes on reading them in its growth stage. Can be listed next to earlier years with the same crop | Cloud-masked 10 m cube (SCL), phenology calendar |
| **Difference from peak** | How far current NDVI is from the highest NDVI of an earlier period. Not a yield estimate | NDVI minus the per-pixel historical maximum |
| **Fire damage** | Burn extent and severity after a fire date, 90 days before vs 15 days after | dNBR, USGS severity classes |
| **Land cover change** | Views of bare soil, landslide scars and urban green space. Forest loss is measured against the same season of the previous year | Dedicated evalscripts, max NDVI difference |

Every result can be downloaded as a PDF report, as GeoTIFF maps in WGS84 for QGIS and similar software, and as
a GeoJSON file with the drawn boundary and the measured values.

## Screenshots

The interface is in Turkish. Every map and chart shows real measurements.

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/season.jpg" alt="Settings, map and result side by side"><br><sub>Settings, map and result side by side. Fields near Çumra, Konya, in September 2025</sub></td>
    <td width="50%" valign="top"><img src="docs/images/report.jpg" alt="Seasonal report with a time series"><br><sub>The report below the map. Plant cover of the same fields, April to September 2025</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/fire.jpg" alt="Burn severity map of the Manavgat fire"><br><sub>Burn severity after the Manavgat fire of 28 July 2021</sub></td>
    <td width="50%" valign="top"><img src="docs/images/guide.jpg" alt="Guide page with measured reflectance curves"><br><sub>The guide explains the indices with measurements of one field, bare and covered</sub></td>
  </tr>
</table>

Contains modified Copernicus Sentinel data (2021, 2025). Base map © OpenStreetMap contributors.

## Architecture

```mermaid
flowchart LR
    UI["Browser<br/>Leaflet map + forms"] -->|JSON: polygon, dates| API["Flask blueprints<br/>Pydantic validation"]
    API --> SVC["Analysis services"]
    SVC --> CLIENT["SentinelClient"]
    CLIENT -->|"evalscript (FLOAT32)"| SH[("Sentinel Hub<br/>Process API")]
    CLIENT --> NORM["Index normalisation"]
    NORM --> SVC
    SVC --> ML["Statistics & ML<br/>NumPy · scikit-learn"]
    ML --> OUT["Stats + charts<br/>(base64 PNG)"]
    OUT --> API
```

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

## Spectral indices

| Index | Formula (Sentinel-2 bands) | Used for |
|---|---|---|
| NDVI | (B8A − B04) / (B8A + B04) | Vegetation cover |
| EVI | 2.5 · (B8A − B04) / (B8A + 6·B04 − 7.5·B02 + 1) | Cover in dense canopies |
| NDRE | (B8A − B05) / (B8A + B05) | Chlorophyll |
| NDMI | (B8A − B11) / (B8A + B11) | Canopy water content |
| MSI | B11 / B8A | Canopy water relative to the field |
| NBR / dNBR | (B8A − B12) / (B8A + B12), dNBR = NBR<sub>pre</sub> − NBR<sub>post</sub> | Burn severity |

Every index uses the narrow NIR band B8A. Observations flagged by the Scene Classification Layer
(SCL) as cloud, cloud shadow, cirrus, snow or no data are discarded. Each pixel then takes its most
recent clear observation in the requested range (or the highest value, for max NDVI). Pixels
without a clear observation are returned as missing rather than as zero.

## How the measurements are kept reliable

- **Clouds are missing data, not zeros.** Cloud, cloud shadow, cirrus and snow pixels are dropped before an
  index is calculated. A field analysis returns no result when less than half of the area is clear.
- **Only the drawn area counts.** Pixels outside the polygon never enter a mean or a chart.
- **Bare soil is kept out.** The NDRE and moisture analyses use only pixels with an NDVI of at least 0.2, where
  sparse vegetation starts according to the USGS.
- **Published ranges are named.** Vegetation cover follows the
  [USGS NDVI ranges](https://www.usgs.gov/special-topics/remote-sensing-phenology/science/ndvi-foundation-remote-sensing-phenology)
  and burn severity follows the USGS dNBR classes (Key and Benson, 2006). The stress reference is the 95th
  percentile of the field ([Holland and Schepers, 2013](https://doi.org/10.1007/s11119-012-9301-6)).
- **Unsourced limits are marked.** `src/terrascope/config/thresholds.py` names the source of each limit or marks it
  as uncalibrated. The change, stress and season reports also say which marking limit is a choice of the
  application.
- **No verdict without evidence.** Earlier versions gave health grades and risk levels. In a test on fields in five
  places the same field moved between grades as the season went on. The labels mostly reflected
  the time of the season, so they were removed.

## Getting started

### Requirements

- Python 3.12
- To analyse your own areas, a [Sentinel Hub](https://www.sentinel-hub.com/) account with
  an OAuth client

### Setup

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

### Configuration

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

### Credentials and examples

Visitors can enter their own Sentinel Hub OAuth client with the key button. The page `/api-key` explains
step by step how to get one: Sentinel Hub offers a [30-day trial](https://insights.planet.com/sign-up/) that
asks for no payment details. The browser keeps the client until the tab is closed and sends it with each analysis. The server uses it for that
request only and neither stores nor logs it. Every analysis page also has a ready-made example that runs
the same code on recorded imagery and needs no credentials. `python tools/record_samples.py` records it again.

### Production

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

### Free hosting on Render

`render.yaml` describes the service for the free plan of [Render](https://render.com/). In the Render dashboard
choose **New > Blueprint** and select the repository. The secret key is generated and one analysis runs at a
time, which fits in the 512 MB of the plan. No Sentinel Hub credentials are configured, so visitors use the
examples or their own.

A free service stops after 15 minutes without a visitor. The next visit starts it again, which can take about a
minute.

## API

All analysis endpoints accept a JSON body and return JSON. The area is given as `bbox`,
`[min_lon, min_lat, max_lon, max_lat]` in WGS84 (a comma-separated string is also accepted),
or as `geometry`, a GeoJSON `Polygon` or `MultiPolygon`. A geometry replaces the bounding box
and restricts every analysis to the pixels inside it. The area is limited to 2,500 km². Dates
use `YYYY-MM-DD`.

| Endpoint | Body |
|---|---|
| `POST /get_satellite_image` | `bbox`, `start_date`, `end_date`, `mode` |
| `POST /agricultural_analysis` | `bbox`, `start_date`, `end_date` |
| `POST /ndvi_anomaly` | `bbox`, `start_date_1`, `end_date_1`, `start_date_2`, `end_date_2`, `method?`, `contamination?` |
| `POST /ndre_analysis` | `bbox`, `start_date`, `end_date` |
| `POST /moisture_analysis` | `bbox`, `start_date`, `end_date`, `contamination?` |
| `POST /plant_stress` | `bbox`, `start_date`, `end_date` |
| `POST /parcel_analysis` | `bbox`, `end_date`, `crop_type` (`bugday`, `misir`, `aycicegi`, `pamuk`), `same_crop_years?` (list of earlier years) |
| `POST /peak_ndvi_analysis` | `bbox`, `current_date`, `historical_start_date`, `historical_end_date` |
| `POST /fire_analysis` | `bbox`, `fire_date` |
| `POST /green_city_analysis` | `bbox`, `start_date`, `end_date`, `mode` |

Example:

```bash
curl -X POST http://127.0.0.1:5000/ndvi_anomaly \
  -H "Content-Type: application/json" \
  -d '{"bbox": [32.45, 37.85, 32.50, 37.89],
       "start_date_1": "2025-05-01", "end_date_1": "2025-05-20",
       "start_date_2": "2025-07-01", "end_date_2": "2025-07-20"}'
```

Credentials are optional request headers: `X-Sentinel-Client-Id` and
`X-Sentinel-Client-Secret`. `POST /<analysis>/sample` returns the ready-made example and
`POST /credentials/check` tries the credentials.

`POST /<analysis>/pdf` and `POST /<analysis>/geotiff` take the same body and return the report as PDF or the
maps as a ZIP file of GeoTIFFs. Imagery comes from the cache when the same analysis ran before.

Every map in a response is also listed in `layers` with its `title`, `legend` and `image`: a PNG that
covers the bounding box of the area exactly and is transparent where there is no data.

Error responses:

| Status | `code` | When |
|---|---|---|
| 400 | `INVALID_REQUEST` | Missing or invalid fields (see `details`) |
| 401 | `CREDENTIALS_REQUIRED`, `CREDENTIALS_REJECTED` | No credentials, or Sentinel Hub does not accept them |
| 403 | `ACCOUNT_REFUSED` | The account is expired or out of units |
| 422 | `NO_DATA` | No usable imagery for the area and dates |
| 429 | `RATE_LIMITED` | Too many analyses from one address (see `Retry-After`) |
| 429 | `QUOTA_EXCEEDED` | The analysis does not fit in the daily unit budget |
| 503 | `SERVER_BUSY` | Other analyses occupied the server for too long |
| 502 | `UPSTREAM_ERROR` | Sentinel Hub request failed |
| 500 | `INTERNAL_ERROR` | Unexpected server error |

## Development

```bash
make check      # ruff lint + format check, mypy, pytest
make format     # apply ruff formatting
pre-commit install
```

Tests do not call Sentinel Hub. External requests are replaced with fakes. CI runs the same
checks on every push and pull request.

## Data

Apart from the small recordings behind the examples (modified Copernicus Sentinel data, about 0.5 MB), the
repository holds no datasets and no trained models. Imagery is fetched on demand from Sentinel Hub,
and anomaly detection fits its scikit-learn estimators on the requested area.

The pictures and charts of the home page and the guide are measurements too. `tools/render_home_images.py` and
`tools/render_guide_figures.py` make them again.

## Limitations

TerraScope is under active development. Results should be treated as decision support, not as
agronomic advice:

- Vegetation stress compares a field with itself: it needs a single crop per drawing, misses problems
  that affect the whole field evenly and does not identify causes.
- The limits for marking stress and NDVI declines are **uncalibrated**. They show where to look first, not
  whether a crop is in trouble. The stress report also gives the marked area for two other limits, because the
  share depends strongly on the choice.
- Bare soil, landslide and green space maps are visualisations without field validation. The forest loss limits
  come from a public script that gives no validation either.
- Time series are built from one Process API request per window, sent concurrently. A full
  season takes about 10 seconds for a single field and about a minute at the area limit.
- Parcel analysis reports measured values, not a risk score: no suitable published limits were found.
  Growth stages come from a general crop calendar, not from the field.
- Earlier years are compared only when the user says the field held the same crop. The values are listed
  without a rating: at most a few years are comparable, and weather and sowing dates differ.
- All indices use band B8A, which has a native resolution of 20 m, so details smaller than that are not
  resolved although rasters are sampled at 10 m.
- Rasters are sampled at 10 m up to 1,024 px per side. Larger areas are sampled more coarsely.

## Roadmap

- Faster time series via the Statistical API
- Structured JSON results for every analysis, rendered by templates
- Saved parcels and analysis history

## Acknowledgements

- Contains modified Copernicus Sentinel data, processed with Sentinel Hub.
- Map rendering by [Leaflet](https://leafletjs.com/) with OpenStreetMap tiles
  (© OpenStreetMap contributors).
- Most scripts in `src/terrascope/evalscripts/imagery/` are adapted from the
  [Sentinel Hub custom scripts](https://custom-scripts.sentinel-hub.com/) collection
  (CC BY-SA 4.0). Each adapted file names its source.

## License

[MIT](LICENSE) © 2026 Şebnem Başak
