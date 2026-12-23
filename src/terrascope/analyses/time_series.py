"""Decline and trend detection for index time series."""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from terrascope.config.thresholds import NDVI_DECLINE, NDVI_TREND


def detect_declines(
    series: Sequence[float], threshold: float = NDVI_DECLINE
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


@dataclass(frozen=True)
class Trend:
    """Latest lasting move of a series, from its highest or lowest point to its last one."""

    start: int
    end: int
    change: float


def detect_trend(series: Sequence[float], threshold: float = NDVI_TREND) -> Trend | None:
    """Find where the series is heading, ignoring NaN points.

    A single line through a whole season hides the fall after its peak, so the move is measured
    from the most recent extreme that the last point clearly differs from.

    Args:
        series: Values at regular steps.
        threshold: Smallest mean change per step that counts as a move.

    Returns:
        The move, or ``None`` when the series is flat or has fewer than two points.
    """
    clear = [(value, i) for i, value in enumerate(series) if np.isfinite(value)]
    if not clear:
        return None
    last_value, last = clear[-1]
    # On ties the later point wins, so a plateau counts as part of the peak or trough.
    highest = max(clear)
    lowest = min(clear, key=lambda point: (point[0], -point[1]))
    for value, i in sorted((highest, lowest), key=lambda point: point[1], reverse=True):
        change = last_value - value
        if i < last and abs(change) / (last - i) > threshold:
            return Trend(i, last, change)
    return None
