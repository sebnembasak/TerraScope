"""Burn severity classes from the differenced Normalized Burn Ratio (dNBR).

Class bounds follow the USGS FIREMON scheme (Key & Benson, 2006), with
``dNBR = NBR_pre - NBR_post``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

BURNED_THRESHOLD = 0.1


@dataclass(frozen=True)
class SeverityClass:
    """A dNBR interval ``[lower, upper)`` with its display label and colour."""

    label: str
    lower: float
    upper: float
    color: str


SEVERITY_CLASSES: tuple[SeverityClass, ...] = (
    SeverityClass("Yüksek yeniden büyüme", -math.inf, -0.25, "#1a9850"),
    SeverityClass("Düşük yeniden büyüme", -0.25, -0.1, "#91cf60"),
    SeverityClass("Yanmamış", -0.1, 0.1, "#d9d9d9"),
    SeverityClass("Düşük şiddet", 0.1, 0.27, "#fee08b"),
    SeverityClass("Orta-düşük şiddet", 0.27, 0.44, "#fdae61"),
    SeverityClass("Orta-yüksek şiddet", 0.44, 0.66, "#f46d43"),
    SeverityClass("Yüksek şiddet", 0.66, math.inf, "#a50026"),
)

_INNER_BOUNDS = np.array([c.lower for c in SEVERITY_CLASSES[1:]])


@dataclass(frozen=True)
class SeveritySummary:
    """Pixel shares of a dNBR map. Shares are relative to the valid (clear) pixels."""

    valid_fraction: float
    burned_fraction: float
    class_fractions: tuple[float, ...]


def classify(dnbr: npt.ArrayLike) -> np.ndarray:
    """Map dNBR values to indices into :data:`SEVERITY_CLASSES`. NaN stays NaN."""
    values = np.asarray(dnbr, dtype=np.float64)
    classes = np.digitize(values, _INNER_BOUNDS).astype(np.float64)
    classes[~np.isfinite(values)] = np.nan
    return classes


def summarize(dnbr: npt.ArrayLike) -> SeveritySummary:
    """Summarize a dNBR map into class shares and the burned share (dNBR >= 0.1)."""
    values = np.asarray(dnbr, dtype=np.float64)
    valid = values[np.isfinite(values)]
    if values.size == 0 or valid.size == 0:
        return SeveritySummary(0.0, 0.0, (0.0,) * len(SEVERITY_CLASSES))

    counts = np.bincount(np.digitize(valid, _INNER_BOUNDS), minlength=len(SEVERITY_CLASSES))
    return SeveritySummary(
        valid_fraction=valid.size / values.size,
        burned_fraction=float(np.mean(valid >= BURNED_THRESHOLD)),
        class_fractions=tuple(float(c) / valid.size for c in counts),
    )
