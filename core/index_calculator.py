"""Reference NumPy implementations of spectral indices over reflectance bands.

Inputs are same-shaped arrays of surface reflectance in [0, 1]; a zero denominator yields NaN.
"""

from __future__ import annotations

import numpy as np


def _safe_ratio(num: np.ndarray, den: np.ndarray) -> np.ndarray:
    """Divide element-wise, returning NaN where the denominator is zero."""
    with np.errstate(invalid="ignore", divide="ignore"):
        result = np.where(den == 0, np.nan, num / den)
    return result.astype(np.float32)


def ndvi(nir: np.ndarray, red: np.ndarray) -> np.ndarray:
    """Normalized Difference Vegetation Index (B8A, B04), in [-1, 1]."""
    nir, red = np.asarray(nir, np.float32), np.asarray(red, np.float32)
    return np.clip(_safe_ratio(nir - red, nir + red), -1.0, 1.0)


def ndre(nir: np.ndarray, red_edge: np.ndarray) -> np.ndarray:
    """Normalized Difference Red Edge index (B8A, B05), in [-1, 1]."""
    nir, re = np.asarray(nir, np.float32), np.asarray(red_edge, np.float32)
    return np.clip(_safe_ratio(nir - re, nir + re), -1.0, 1.0)


def ndmi(nir: np.ndarray, swir1: np.ndarray) -> np.ndarray:
    """Normalized Difference Moisture Index (B8A, B11), in [-1, 1]."""
    nir, s1 = np.asarray(nir, np.float32), np.asarray(swir1, np.float32)
    return np.clip(_safe_ratio(nir - s1, nir + s1), -1.0, 1.0)


def evi(
    nir: np.ndarray,
    red: np.ndarray,
    blue: np.ndarray,
    G: float = 2.5,
    C1: float = 6.0,
    C2: float = 7.5,
    L: float = 1.0,
) -> np.ndarray:
    """Enhanced Vegetation Index (B8A, B04, B02), clipped to [-1, 1]."""
    nir = np.asarray(nir, np.float32)
    red = np.asarray(red, np.float32)
    blue = np.asarray(blue, np.float32)
    den = nir + C1 * red - C2 * blue + L
    return np.clip(_safe_ratio(G * (nir - red), den), -1.0, 1.0)


def msi(swir1: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """Moisture Stress Index (B11 / B8A), clipped to its practical range [0, 3]."""
    s1 = np.asarray(swir1, np.float32)
    nir = np.asarray(nir, np.float32)
    return np.clip(_safe_ratio(s1, nir), 0.0, 3.0)


def nbr(nir: np.ndarray, swir2: np.ndarray) -> np.ndarray:
    """Normalized Burn Ratio (B8A, B12), in [-1, 1]."""
    nir = np.asarray(nir, np.float32)
    s2 = np.asarray(swir2, np.float32)
    return np.clip(_safe_ratio(nir - s2, nir + s2), -1.0, 1.0)


def dnbr(nbr_pre: np.ndarray, nbr_post: np.ndarray) -> np.ndarray:
    """Differenced NBR (pre minus post), in [-2, 2]; positive values indicate burning.

    USGS severity classes start at 0.10 (low), 0.27 (moderate-low), 0.44 (moderate-high)
    and 0.66 (high).
    """
    pre = np.asarray(nbr_pre, np.float32)
    post = np.asarray(nbr_post, np.float32)
    return np.clip(pre - post, -2.0, 2.0)


def bai(nir: np.ndarray, red: np.ndarray) -> np.ndarray:
    """Burned Area Index (B8A, B04), most sensitive to charcoal and fresh burn scars."""
    nir = np.asarray(nir, np.float32)
    red = np.asarray(red, np.float32)
    den = (0.1 - red) ** 2 + (0.06 - nir) ** 2
    return _safe_ratio(np.ones_like(den), den)


_CALCULATORS = {
    "ndvi": lambda bands: ndvi(bands["nir"], bands["red"]),
    "ndre": lambda bands: ndre(bands["nir"], bands["red_edge"]),
    "ndmi": lambda bands: ndmi(bands["nir"], bands["swir1"]),
    "evi": lambda bands: evi(bands["nir"], bands["red"], bands["blue"]),
    "msi": lambda bands: msi(bands["swir1"], bands["nir"]),
    "nbr": lambda bands: nbr(bands["nir"], bands["swir2"]),
    "dnbr": lambda bands: dnbr(bands["nbr_pre"], bands["nbr_post"]),
    "bai": lambda bands: bai(bands["nir"], bands["red"]),
}


def calculate(index: str, bands: dict[str, np.ndarray]) -> np.ndarray:
    """Compute an index by name from a mapping of band arrays.

    Args:
        index: Index name, case-insensitive.
        bands: Band arrays keyed by role, e.g. ``nir``, ``red`` or ``swir1``.

    Returns:
        The index as a float32 array.

    Raises:
        ValueError: If the index is unknown.
        KeyError: If a required band is missing.
    """
    fn = _CALCULATORS.get(index.lower())
    if fn is None:
        raise ValueError(f"Bilinmeyen indeks: {index!r}. Geçerliler: {list(_CALCULATORS)}")
    return fn(bands)
