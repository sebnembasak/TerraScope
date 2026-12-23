"""Interface between the analyses and the provider of satellite rasters."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Protocol

import numpy as np

from terrascope.core.area import AreaLike


@dataclass(frozen=True)
class IndexQuery:
    """One index raster over an inclusive date range."""

    start: date
    end: date
    index: str


class ImagerySource(Protocol):
    """Source of Sentinel-2 rasters over an area of interest."""

    def fetch_image(self, area: AreaLike, start: date, end: date, mode: str) -> np.ndarray:
        """Return the raw output of a visualisation mode as ``(H, W)`` or ``(H, W, C)``."""
        ...

    def fetch_indices(self, area: AreaLike, queries: Sequence[IndexQuery]) -> list[np.ndarray]:
        """Return one cleaned 2D index raster per query, in query order."""
        ...

    def fetch_cube(self, area: AreaLike, target: date) -> dict[str, np.ndarray] | None:
        """Return cloud-free index rasters before a date, or ``None`` when all pixels are cloudy."""
        ...
