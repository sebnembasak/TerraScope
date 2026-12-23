"""Decline and trend detection for index time series."""

from collections.abc import Sequence
from itertools import pairwise

import numpy as np

from analyses.anomaly_detection import NDVI_DECLINE_THRESHOLD


def detect_declines(
    series: Sequence[float], threshold: float = NDVI_DECLINE_THRESHOLD
) -> list[tuple[int, float]]:
    """Find points that dropped sharply from the previous non-NaN point.

    An absolute change is used because z-scores are scale-free: over a handful of points they
    flag negligible noise in a flat series and miss a lasting drop.

    Returns:
        ``(index, change)`` pairs with ``change <= threshold``, in series order.
    """
    clear = [(i, value) for i, value in enumerate(series) if np.isfinite(value)]
    changes = [(i, value - previous) for (_, previous), (i, value) in pairwise(clear)]
    return [(i, change) for i, change in changes if change <= threshold]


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
