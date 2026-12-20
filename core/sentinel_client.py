"""Sentinel Hub Process API client for Sentinel-2 L2A rasters."""

from __future__ import annotations

import datetime
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from sentinelhub import (
    CRS,
    BBox,
    DataCollection,
    Geometry,
    MimeType,
    SentinelHubDownloadClient,
    SentinelHubRequest,
    bbox_to_dimensions,
)

from analyses.evalscript_utils import get_evalscript
from core.area import AreaLike, as_area
from evalscripts.spectral_indices import CLEAR_PIXEL_JS
from sentinel_hub_config import get_sentinel_hub_config
from utils.normalizer import normalize

BBoxCoords = AreaLike

MAX_PARALLEL_REQUESTS = 6


@dataclass(frozen=True)
class IndexQuery:
    """One evalscript output over a time range."""

    start_date: str
    end_date: str
    index: str


_CUBE_EVALSCRIPT = f"""//VERSION=3
function setup() {{
  return {{
    input: [{{ bands: ["B04", "B05", "B8A", "B11", "SCL", "dataMask"] }}],
    output: {{ bands: 6, sampleType: "FLOAT32" }},
    mosaicking: "ORBIT"
  }};
}}

{CLEAR_PIXEL_JS}

function evaluatePixel(samples, scenes) {{
  const i = latestClearIndex(samples, scenes);
  if (i < 0) return [NaN, NaN, NaN, NaN, NaN, NaN];
  const s = samples[i];
  const ndvi = (s.B8A - s.B04) / (s.B8A + s.B04);
  const ndre = (s.B8A - s.B05) / (s.B8A + s.B05);
  const ndmi = (s.B8A - s.B11) / (s.B8A + s.B11);
  const ccci = ndvi > 0.1 ? ndre / ndvi : 0;
  return [ndvi, ndre, ndmi, ccci, s.B8A, s.B04];
}}
"""


def _spatial_args(area: BBoxCoords) -> tuple[BBox, Geometry | None]:
    """Request extent plus, for polygon areas, the geometry that masks pixels outside it."""
    aoi = as_area(area)
    geometry = Geometry(aoi.polygon, crs=CRS.WGS84) if aoi.polygon is not None else None
    return BBox(bbox=aoi.bbox, crs=CRS.WGS84), geometry


class SentinelClient:
    """Fetch evalscript outputs and multi-index cubes with a shared configuration."""

    def __init__(self) -> None:
        self._config = get_sentinel_hub_config()

    def fetch(
        self,
        bbox_coords: BBoxCoords,
        start_date: str,
        end_date: str,
        mode: str,
        size: tuple[int, int] = (512, 512),
    ) -> np.ndarray:
        """Run the evalscript registered for ``mode`` over a WGS84 bounding box.

        Args:
            bbox_coords: ``(min_lon, min_lat, max_lon, max_lat)``.
            start_date: First day of the time range, ISO format.
            end_date: Last day of the time range, ISO format.
            mode: Evalscript mode, e.g. ``"ndvi"``.
            size: Output size in pixels as ``(width, height)``.

        Returns:
            An ``(H, W)`` or ``(H, W, C)`` array, or an empty array when nothing is returned.
        """
        data = self._request(bbox_coords, start_date, end_date, mode, size).get_data()
        return data[0] if data else np.array([])

    def fetch_many(
        self,
        bbox_coords: BBoxCoords,
        queries: Sequence[IndexQuery],
        size: tuple[int, int] = (512, 512),
        max_threads: int = MAX_PARALLEL_REQUESTS,
    ) -> list[np.ndarray]:
        """Fetch several evalscript outputs over one bounding box concurrently.

        Returns:
            One array per query, in query order.
        """
        if not queries:
            return []
        requests = [
            self._request(bbox_coords, q.start_date, q.end_date, q.index, size) for q in queries
        ]
        client = SentinelHubDownloadClient(config=self._config)
        data = client.download(
            [request.download_list[0] for request in requests], max_threads=max_threads
        )
        return [np.asarray(item) for item in data]

    def _request(
        self,
        bbox_coords: BBoxCoords,
        start_date: str,
        end_date: str,
        mode: str,
        size: tuple[int, int],
    ) -> SentinelHubRequest:
        bbox, geometry = _spatial_args(bbox_coords)
        return SentinelHubRequest(
            evalscript=get_evalscript(mode),
            input_data=[
                SentinelHubRequest.input_data(
                    data_collection=DataCollection.SENTINEL2_L2A,
                    time_interval=(start_date, end_date),
                )
            ],
            responses=[SentinelHubRequest.output_response("default", MimeType.TIFF)],
            size=size,
            config=self._config,
            bbox=bbox,
            geometry=geometry,
        )

    def fetch_cube(
        self,
        bbox_coords: BBoxCoords,
        target_date: str,
        lookback_days: int = 20,
    ) -> dict | None:
        """Fetch a cloud-masked multi-index cube at native 10 m resolution.

        Each pixel takes its most recent clear observation within ``lookback_days`` before
        ``target_date``; pixels without one are NaN.

        Returns:
            Arrays keyed by ``ndvi``, ``ndre``, ``ndmi``, ``ccci``, ``nir`` and ``red``, or
            ``None`` when no pixel has a clear observation.
        """
        bbox, geometry = _spatial_args(bbox_coords)
        size = bbox_to_dimensions(bbox, resolution=10)

        date_obj = datetime.datetime.strptime(target_date, "%Y-%m-%d")
        start_date = (date_obj - datetime.timedelta(days=lookback_days)).strftime("%Y-%m-%d")

        request = SentinelHubRequest(
            evalscript=_CUBE_EVALSCRIPT,
            input_data=[
                SentinelHubRequest.input_data(
                    data_collection=DataCollection.SENTINEL2_L2A,
                    time_interval=(start_date, target_date),
                )
            ],
            responses=[SentinelHubRequest.output_response("default", MimeType.TIFF)],
            size=size,
            config=self._config,
            bbox=bbox,
            geometry=geometry,
        )

        data = request.get_data()
        if not data:
            return None

        img = data[0]
        if np.all(np.isnan(img[..., 0])):
            return None

        return {
            "ndvi": img[..., 0],
            "ndre": img[..., 1],
            "ndmi": img[..., 2],
            "ccci": img[..., 3],
            "nir": img[..., 4],
            "red": img[..., 5],
        }


_default_client: SentinelClient | None = None


def _client() -> SentinelClient:
    global _default_client
    if _default_client is None:
        _default_client = SentinelClient()
    return _default_client


def _as_index_2d(raw: np.ndarray, index: str) -> np.ndarray:
    if raw.size == 0:
        return raw
    data = normalize(raw, index)
    return data[..., 0] if data.ndim == 3 else data


def fetch_data(
    bbox_coords: BBoxCoords,
    start_date: str,
    end_date: str,
    mode: str,
) -> np.ndarray:
    """Fetch an evalscript output with a lazily created module-level client."""
    return _client().fetch(bbox_coords, start_date, end_date, mode)


def fetch_index(
    bbox_coords: BBoxCoords,
    start_date: str,
    end_date: str,
    index: str,
) -> np.ndarray:
    """Fetch an index raster, clean it with :func:`normalize` and return it as 2D."""
    return _as_index_2d(fetch_data(bbox_coords, start_date, end_date, index), index)


def fetch_indices(bbox_coords: BBoxCoords, queries: Sequence[IndexQuery]) -> list[np.ndarray]:
    """Fetch several index rasters concurrently; same cleaning as :func:`fetch_index`."""
    rasters = _client().fetch_many(bbox_coords, queries)
    return [_as_index_2d(raw, query.index) for raw, query in zip(rasters, queries, strict=True)]
