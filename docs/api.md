# API

[Back to the README](../README.md)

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
