"""Index-specific cleanup of Sentinel Hub index rasters.

Every index evalscript returns FLOAT32 physical values, so no rescaling is applied:
values are only sanitised (non-finite to NaN) and clipped to the index's valid range.
"""

from __future__ import annotations

from typing import Final

import numpy as np
import numpy.typing as npt

FloatArray = npt.NDArray[np.float32]

INDEX_RANGES: Final[dict[str, tuple[float, float]]] = {
    "ndvi": (-1.0, 1.0),
    "max_ndvi": (-1.0, 1.0),
    "ndre": (-1.0, 1.0),
    "ndmi": (-1.0, 1.0),
    "nbr": (-1.0, 1.0),
    # EVI is unbounded where its denominator approaches zero; such pixels are clipped.
    "evi": (-1.0, 1.0),
    # MSI (B11 / NIR) above 3 only occurs over non-vegetated or saturated pixels.
    "msi": (0.0, 3.0),
    "dnbr": (-2.0, 2.0),
}


def normalize(data: npt.ArrayLike, index: str) -> FloatArray:
    """Sanitise and clip a raster to the valid range of ``index``.

    Args:
        data: Raw raster values returned by Sentinel Hub.
        index: Index name, case-insensitive (see ``INDEX_RANGES``).

    Returns:
        A float32 copy where non-finite values are NaN and the rest are clipped.

    Raises:
        ValueError: If ``index`` is not a known index.
    """
    key = index.lower()
    if key not in INDEX_RANGES:
        raise ValueError(f"Unknown index {index!r}; expected one of {sorted(INDEX_RANGES)}.")
    low, high = INDEX_RANGES[key]

    values = np.array(data, dtype=np.float32)
    values[~np.isfinite(values)] = np.nan
    return np.clip(values, low, high)


def normalize_ndvi(data: npt.ArrayLike) -> FloatArray:
    """Normalise an NDVI raster."""
    return normalize(data, "ndvi")


def normalize_ndre(data: npt.ArrayLike) -> FloatArray:
    """Normalise an NDRE raster."""
    return normalize(data, "ndre")


def normalize_ndmi(data: npt.ArrayLike) -> FloatArray:
    """Normalise an NDMI raster."""
    return normalize(data, "ndmi")


def normalize_nbr(data: npt.ArrayLike) -> FloatArray:
    """Normalise an NBR raster."""
    return normalize(data, "nbr")


def normalize_evi(data: npt.ArrayLike) -> FloatArray:
    """Normalise an EVI raster."""
    return normalize(data, "evi")


def normalize_msi(data: npt.ArrayLike) -> FloatArray:
    """Normalise an MSI raster."""
    return normalize(data, "msi")


def normalize_dnbr(data: npt.ArrayLike) -> FloatArray:
    """Normalise a dNBR raster."""
    return normalize(data, "dnbr")
