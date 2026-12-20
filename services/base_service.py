"""Base class for analysis services."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from core.area import AreaLike
from core.sentinel_client import IndexQuery
from core.sentinel_client import fetch_index as _fetch_index
from core.sentinel_client import fetch_indices as _fetch_indices


class BaseAnalysisService:
    """Give analysis services an overridable index fetcher."""

    def fetch_index(
        self,
        bbox: AreaLike,
        start_date: str,
        end_date: str,
        index: str,
    ) -> np.ndarray:
        """Fetch a cleaned 2D index raster from Sentinel Hub."""
        return _fetch_index(bbox, start_date, end_date, index)

    def fetch_indices(self, bbox: AreaLike, queries: Sequence[IndexQuery]) -> list[np.ndarray]:
        """Fetch several cleaned 2D index rasters concurrently, in query order."""
        return _fetch_indices(bbox, queries)
