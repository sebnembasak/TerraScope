"""Restriction of index rasters to vegetated pixels."""

from __future__ import annotations

import numpy as np

from utils.errors import NoDataError

# Pixels below this NDVI (built-up land, bare soil, water) are not cropland.
VEGETATION_NDVI = 0.20


def vegetated_only(index_2d: np.ndarray, ndvi_2d: np.ndarray) -> np.ndarray:
    """Return a copy of an index raster with NaN wherever ``ndvi_2d`` shows no vegetation.

    Raises:
        NoDataError: If no valid pixel is vegetated.
    """
    vegetated = np.where(ndvi_2d >= VEGETATION_NDVI, index_2d, np.nan)
    if not np.isfinite(vegetated).any():
        raise NoDataError(
            "Seçilen alanda tarımsal vejetasyon tespit edilemedi "
            f"(NDVI eşiği: {VEGETATION_NDVI}). Lütfen tarım arazisi seçin."
        )
    return vegetated


def percent_of_valid(selected: np.ndarray, raster: np.ndarray) -> float:
    """Share of the raster's valid pixels that are selected, in percent."""
    valid = np.isfinite(raster)
    return float((selected & valid).sum() / valid.sum() * 100)
