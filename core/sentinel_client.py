"""Sentinel Hub Process API client for Sentinel-2 L2A rasters."""

from __future__ import annotations

import datetime
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import shapely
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
from core.raster_cache import RasterCache, cache_key
from evalscripts.spectral_indices import CLEAR_PIXEL_JS
from sentinel_hub_config import get_sentinel_hub_config
from utils.normalizer import normalize

BBoxCoords = AreaLike

MAX_PARALLEL_REQUESTS = 6

NATIVE_RESOLUTION_M = 10

# Sentinel Hub rejects outputs above 2500 px per side; the lower cap also bounds processing
# units, rendering time and memory for large areas.
MAX_OUTPUT_PX = 1024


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


def output_size(area: BBoxCoords) -> tuple[int, int]:
    """Return the raster size as ``(width, height)`` in pixels.

    Areas are sampled at 10 m; those that would exceed ``MAX_OUTPUT_PX`` on the longer side are
    sampled more coarsely with their aspect ratio preserved.
    """
    bbox, _ = _spatial_args(area)
    width, height = bbox_to_dimensions(bbox, resolution=NATIVE_RESOLUTION_M)
    scale = min(1.0, MAX_OUTPUT_PX / max(width, height, 1))
    return max(1, round(width * scale)), max(1, round(height * scale))


def _blank_outside(image: np.ndarray, area: BBoxCoords) -> np.ndarray:
    """Paint RGB pixels outside the polygon white.

    Visualisation scripts ignore ``dataMask`` and would colour those pixels as a real class.
    """
    aoi = as_area(area)
    if aoi.polygon is None or image.ndim != 3 or image.shape[2] != 3:
        return image
    height, width = image.shape[:2]
    min_lon, min_lat, max_lon, max_lat = aoi.bbox
    lons = min_lon + (np.arange(width) + 0.5) * (max_lon - min_lon) / width
    lats = max_lat - (np.arange(height) + 0.5) * (max_lat - min_lat) / height
    inside = shapely.contains_xy(aoi.polygon, *np.meshgrid(lons, lats))
    white = 255 if np.issubdtype(image.dtype, np.integer) else 1
    return np.where(inside[..., None], image, np.array(white, dtype=image.dtype))


class SentinelClient:
    """Fetch evalscript outputs and multi-index cubes through a shared disk cache."""

    def __init__(self) -> None:
        self._config = get_sentinel_hub_config()
        self._cache = RasterCache.from_env()

    def fetch(
        self,
        bbox_coords: BBoxCoords,
        start_date: str,
        end_date: str,
        mode: str,
    ) -> np.ndarray:
        """Run the evalscript registered for ``mode`` over a WGS84 bounding box.

        Args:
            bbox_coords: ``(min_lon, min_lat, max_lon, max_lat)``.
            start_date: First day of the time range, ISO format.
            end_date: Last day of the time range, ISO format.
            mode: Evalscript mode, e.g. ``"ndvi"``.

        Returns:
            An ``(H, W)`` or ``(H, W, C)`` array, or an empty array when nothing is returned.
        """
        (raster,) = self._download(
            bbox_coords, [(start_date, end_date, get_evalscript(mode))], max_threads=1
        )
        return _blank_outside(raster, bbox_coords)

    def fetch_many(
        self,
        bbox_coords: BBoxCoords,
        queries: Sequence[IndexQuery],
        max_threads: int = MAX_PARALLEL_REQUESTS,
    ) -> list[np.ndarray]:
        """Fetch several evalscript outputs over one bounding box concurrently.

        Returns:
            One array per query, in query order.
        """
        if not queries:
            return []
        return self._download(
            bbox_coords,
            [(q.start_date, q.end_date, get_evalscript(q.index)) for q in queries],
            max_threads,
        )

    def _download(
        self,
        bbox_coords: BBoxCoords,
        jobs: Sequence[tuple[str, str, str]],
        max_threads: int,
    ) -> list[np.ndarray]:
        """Resolve ``(start_date, end_date, evalscript)`` jobs, requesting only cache misses."""
        downloads = [self._request(bbox_coords, *job).download_list[0] for job in jobs]
        keys = [cache_key({"url": d.url, "body": d.post_values}) for d in downloads]
        rasters: dict[int, np.ndarray] = {}
        if self._cache is not None:
            for i, (_, end_date, _) in enumerate(jobs):
                cached = self._cache.get(keys[i], datetime.date.fromisoformat(end_date))
                if cached is not None:
                    rasters[i] = cached

        missing = [i for i in range(len(jobs)) if i not in rasters]
        if missing:
            client = SentinelHubDownloadClient(config=self._config)
            results = client.download([downloads[i] for i in missing], max_threads=max_threads)
            for i, result in zip(missing, results, strict=True):
                rasters[i] = np.asarray(result)
                if self._cache is not None:
                    self._cache.put(keys[i], rasters[i])
        return [rasters[i] for i in range(len(jobs))]

    def _request(
        self,
        bbox_coords: BBoxCoords,
        start_date: str,
        end_date: str,
        evalscript: str,
    ) -> SentinelHubRequest:
        bbox, geometry = _spatial_args(bbox_coords)
        return SentinelHubRequest(
            evalscript=evalscript,
            input_data=[
                SentinelHubRequest.input_data(
                    data_collection=DataCollection.SENTINEL2_L2A,
                    time_interval=(start_date, end_date),
                )
            ],
            responses=[SentinelHubRequest.output_response("default", MimeType.TIFF)],
            size=output_size(bbox_coords),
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
        """Fetch a cloud-masked multi-index cube.

        Each pixel takes its most recent clear observation within ``lookback_days`` before
        ``target_date``; pixels without one are NaN.

        Returns:
            Arrays keyed by ``ndvi``, ``ndre``, ``ndmi``, ``ccci``, ``nir`` and ``red``, or
            ``None`` when no pixel has a clear observation.
        """
        date_obj = datetime.datetime.strptime(target_date, "%Y-%m-%d")
        start_date = (date_obj - datetime.timedelta(days=lookback_days)).strftime("%Y-%m-%d")

        (img,) = self._download(
            bbox_coords, [(start_date, target_date, _CUBE_EVALSCRIPT)], max_threads=1
        )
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
