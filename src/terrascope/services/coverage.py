"""Checks that enough of the area is visible to draw conclusions from a raster."""

from __future__ import annotations

import numpy as np

from terrascope.core.area import AreaLike, as_area
from terrascope.utils.errors import NoDataError

MIN_CLEAR_FRACTION = 0.5
CLOUDY_MESSAGE = (
    "Seçilen tarihlerde alanın yeterince bulutsuz bir görüntüsü yok. "
    "Tarih aralığını genişletip tekrar deneyin."
)


def is_mostly_clear(index_2d: np.ndarray, inside_fraction: float = 1.0) -> bool:
    """Tell whether at least half of the area has valid pixels.

    Args:
        index_2d: Index raster; pixels outside the area or under clouds are NaN.
        inside_fraction: Share of the raster covered by the area of interest.
    """
    if index_2d.size == 0:
        return False
    return bool(np.isfinite(index_2d).mean() >= MIN_CLEAR_FRACTION * inside_fraction)


def require_mostly_clear(
    index_2d: np.ndarray, area: AreaLike, message: str = CLOUDY_MESSAGE
) -> None:
    """Reject a raster that clouds hide too much of to describe ``area``.

    Args:
        index_2d: Index raster; pixels outside the area or under clouds are NaN.
        area: Area of interest.
        message: Error shown to the user.

    Raises:
        NoDataError: If less than half of the area has valid pixels.
    """
    if not is_mostly_clear(index_2d, as_area(area).inside_fraction):
        raise NoDataError(message)
