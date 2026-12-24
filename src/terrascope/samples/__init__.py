"""Ready-made example of every analysis, for visitors without credentials.

The recordings hold only the rasters, so an example always shows the current analysis code. After
changing a request here or an evalscript, run ``python tools/record_samples.py``.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any


def _rectangle(west: float, south: float, east: float, north: float) -> dict[str, Any]:
    ring = [[west, south], [east, south], [east, north], [west, north], [west, south]]
    return {"type": "Polygon", "coordinates": [ring]}


# Irrigated plain near Çumra, Konya.
_SUMMER_FIELDS = _rectangle(32.9365, 37.5985, 32.9445, 37.6035)
_SINGLE_FIELD = _rectangle(32.9422, 37.6012, 32.944, 37.6034)
_MIXED_FIELDS = _rectangle(32.944, 37.599, 32.96, 37.6035)
_MANAVGAT = _rectangle(31.43, 36.86, 31.47, 36.885)
_KONYA_CITY = _rectangle(32.47, 37.86, 32.50, 37.88)

SAMPLE_REQUESTS: Mapping[str, dict[str, Any]] = {
    "agricultural_analysis": {
        "geometry": _SUMMER_FIELDS,
        "start_date": "2025-04-01",
        "end_date": "2025-09-30",
    },
    "fire_analysis": {"geometry": _MANAVGAT, "fire_date": "2021-07-28"},
    "green_city_analysis": {
        "geometry": _KONYA_CITY,
        "start_date": "2025-07-01",
        "end_date": "2025-07-31",
        "mode": "greencity",
    },
    "moisture_analysis": {
        "geometry": _SUMMER_FIELDS,
        "start_date": "2025-07-01",
        "end_date": "2025-07-15",
        "contamination": 0.05,
    },
    "ndre_analysis": {
        "geometry": _SUMMER_FIELDS,
        "start_date": "2025-07-01",
        "end_date": "2025-07-15",
    },
    "ndvi_anomaly": {
        "geometry": _MIXED_FIELDS,
        "start_date_1": "2025-05-01",
        "end_date_1": "2025-05-15",
        "start_date_2": "2025-07-01",
        "end_date_2": "2025-07-15",
        "method": "threshold",
        "contamination": 0.02,
    },
    "parcel_analysis": {"geometry": _SINGLE_FIELD, "crop_type": "misir", "end_date": "2025-07-15"},
    "plant_stress": {
        "geometry": _SINGLE_FIELD,
        "start_date": "2025-07-01",
        "end_date": "2025-07-15",
    },
    "yield_forecast_analysis": {
        "geometry": _SUMMER_FIELDS,
        "current_date": "2025-07-15",
        "historical_start_date": "2024-06-01",
        "historical_end_date": "2024-08-31",
    },
}


def recording_path(name: str) -> Path:
    """Return the file that holds the rasters of the example of analysis ``name``."""
    return Path(__file__).parent / f"{name}.npz"
