"""Base class for analysis services."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from core.sentinel_client import fetch_index as _fetch_index


class BaseAnalysisService:
    """Give analysis services an overridable index fetcher."""

    def fetch_index(
        self,
        bbox: Sequence[float],
        start_date: str,
        end_date: str,
        index: str,
    ) -> np.ndarray:
        """Fetch a cleaned 2D index raster from Sentinel Hub."""
        return _fetch_index(bbox, start_date, end_date, index)
