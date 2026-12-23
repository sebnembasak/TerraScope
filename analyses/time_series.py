"""Outlier and trend detection for index time series."""

import numpy as np
from scipy.stats import zscore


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
