"""Legacy Sentinel Hub fetch helper and time-series statistics."""

import os
import sys

import numpy as np
from geopy.distance import geodesic
from scipy.stats import zscore
from sentinelhub import CRS, BBox, DataCollection, MimeType, SentinelHubRequest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from analyses.evalscript_utils import get_evalscript
from sentinel_hub_config import get_sentinel_hub_config

NDVI_THRESHOLDS = {
    "healthy": 0.5,
    "mild_stress": 0.3,
    "moderate_stress": 0.1,
    "severe_stress": 0.2,
}


def calculate_area_size(bbox_coords):
    """Return the approximate area of a WGS84 bounding box in square kilometres."""
    lon_min, lat_min, lon_max, lat_max = bbox_coords
    side1 = geodesic((lat_min, lon_min), (lat_min, lon_max)).meters
    side2 = geodesic((lat_min, lon_min), (lat_max, lon_min)).meters
    area_size_sq_m = side1 * side2
    return area_size_sq_m / 1000000.0


def fetch_data(bbox, start_date, end_date, mode):
    """Fetch a 512 x 512 raster for an evalscript mode from Sentinel Hub."""
    bbox = BBox(bbox=bbox, crs=CRS.WGS84)

    request = SentinelHubRequest(
        evalscript=get_evalscript(mode),
        input_data=[
            SentinelHubRequest.input_data(
                data_collection=DataCollection.SENTINEL2_L2A,
                time_interval=(start_date, end_date),
            )
        ],
        responses=[SentinelHubRequest.output_response("default", MimeType.TIFF)],
        bbox=bbox,
        size=(512, 512),
        config=get_sentinel_hub_config(),
    )
    data = request.get_data()
    return data[0] if data else np.array([])


def detect_anomalies(series, threshold=2.0):
    """Return indices of points whose z-score exceeds ``threshold``, ignoring NaN values."""
    series = np.array(series)
    mask = ~np.isnan(series)
    valid_series = series[mask]

    if len(valid_series) < 3 or np.ptp(valid_series) == 0:
        return np.array([], dtype=int), np.array([])

    zs = zscore(valid_series, nan_policy="omit")
    anomalies_local = np.where(np.abs(zs) > threshold)[0]
    original_indices = np.where(mask)[0][anomalies_local]

    return original_indices, zs


def detect_trend(series):
    """Return the slope of a least-squares line through the non-NaN points."""
    series = np.array(series)
    x = np.arange(len(series))
    mask = ~np.isnan(series)
    if np.sum(mask) < 2:
        return 0.0

    try:
        coef = np.polyfit(x[mask], series[mask], 1)[0]
        return coef
    except np.linalg.LinAlgError:
        return 0.0


def normalize_data(data, mode):
    """Rescale 8-bit or reflectance-scaled rasters heuristically and clip to [-1, 1]."""
    if data is None or data.size == 0:
        return np.array([])

    data = data.astype(np.float32)
    min_val, max_val = np.nanmin(data), np.nanmax(data)

    if (-1.0 <= min_val <= 1.0 and -1.0 <= max_val <= 1.0) or (min_val >= 0.0 and max_val <= 1.0):
        norm = data
    elif max_val <= 255:
        norm = data / 255.0
    elif max_val <= 10000:
        norm = data / 10000.0
    else:
        norm = data

    norm = np.clip(norm, -1.0, 1.0)
    return norm


def _calculate_index_ratios(index_2d, thresholds):
    """Return the percentage of valid pixels in each threshold class, summing to 100."""
    if index_2d.size == 0 or np.all(np.isnan(index_2d)):
        return {key: 0.0 for key in thresholds}

    valid_mask = ~np.isnan(index_2d)
    total_valid = np.sum(valid_mask)
    if total_valid == 0:
        return {key: 0.0 for key in thresholds}

    ratios = {}
    keys = list(thresholds.keys())

    for i, key in enumerate(keys):
        if i == len(keys) - 1:
            lower_bound = thresholds.get(keys[i - 1]) if i > 0 else -np.inf
            upper_bound = thresholds[key]

            if "severe_stress" in key:
                count = np.sum(index_2d[valid_mask] <= upper_bound)
            else:
                count = np.sum(index_2d[valid_mask] > lower_bound)

        else:
            lower_bound = thresholds.get(keys[i - 1]) if i > 0 else -np.inf
            upper_bound = thresholds[key]

            count = np.sum(
                (index_2d[valid_mask] > lower_bound) & (index_2d[valid_mask] <= upper_bound)
            )

        ratios[key] = (count / total_valid) * 100.0

    current_sum = sum(ratios.values())
    if current_sum > 0:
        scaling_factor = 100.0 / current_sum
        ratios = {k: v * scaling_factor for k, v in ratios.items()}

    return ratios


# Upper bounds of each class, in ascending order.
NDVI_THRESHOLDS_RATIO = {
    "severe_stress": NDVI_THRESHOLDS["moderate_stress"],
    "moderate_stress": NDVI_THRESHOLDS["mild_stress"],
    "mild_stress": NDVI_THRESHOLDS["healthy"],
    "healthy": 1.0,
}

MSI_THRESHOLDS_RATIO = {
    "low_stress": 0.8,
    "moderate_stress": 1.2,
    "high_stress": 1.6,
}

# (lower, upper, label) bands of NDMI moisture content.
NDMI_THRESHOLDS_LABELS = [
    (0.4, 1.0, "Yüksek Nem / Su Yüzeyi"),
    (0.2, 0.4, "Orta-Yüksek Nem"),
    (0.0, 0.2, "Düşük Nem / Hafif Stres"),
    (-0.2, 0.0, "Orta Stres / Kuru Bitki Örtüsü"),
    (-1.0, -0.2, "Şiddetli Stres / Çıplak Toprak"),
]
