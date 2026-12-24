"""Sentinel Hub Process API client for Sentinel-2 L2A rasters."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, timedelta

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
    SentinelHubSession,
    SHConfig,
    bbox_to_dimensions,
)

from terrascope.core.area import AreaLike, as_area
from terrascope.core.credentials import PROVIDERS, Credentials, get_sentinel_hub_config
from terrascope.core.imagery import IndexQuery
from terrascope.core.raster_cache import RasterCache, cache_key
from terrascope.core.unit_budget import UnitBudget, estimate_units
from terrascope.evalscripts.registry import get_evalscript
from terrascope.evalscripts.spectral_indices import CUBE_EVALSCRIPT
from terrascope.utils.normalizer import normalize

MAX_PARALLEL_REQUESTS = 6

NATIVE_RESOLUTION_M = 10

# Sentinel Hub rejects outputs above 2500 px per side; the lower cap also bounds processing
# units, rendering time and memory for large areas.
MAX_OUTPUT_PX = 1024

CUBE_LOOKBACK_DAYS = 20
CUBE_LAYERS = ("ndvi", "ndre", "ndmi", "ccci", "nir", "red")


_COPERNICUS_URL = PROVIDERS["copernicus"].base_url
# A collection carries the address that requests go to, which overrides the configured one.
_COLLECTIONS = {
    PROVIDERS["sentinelhub"].base_url: DataCollection.SENTINEL2_L2A,
    _COPERNICUS_URL: DataCollection.SENTINEL2_L2A.define_from(
        "SENTINEL2_L2A_COPERNICUS", service_url=_COPERNICUS_URL
    ),
}


def _spatial_args(area: AreaLike) -> tuple[BBox, Geometry | None]:
    """Request extent plus, for polygon areas, the geometry that masks pixels outside it."""
    aoi = as_area(area)
    geometry = Geometry(aoi.polygon, crs=CRS.WGS84) if aoi.polygon is not None else None
    return BBox(bbox=aoi.bbox, crs=CRS.WGS84), geometry


def output_size(area: AreaLike) -> tuple[int, int]:
    """Return the raster size as ``(width, height)`` in pixels.

    Areas are sampled at 10 m; those that would exceed ``MAX_OUTPUT_PX`` on the longer side are
    sampled more coarsely with their aspect ratio preserved.
    """
    bbox, _ = _spatial_args(area)
    width, height = bbox_to_dimensions(bbox, resolution=NATIVE_RESOLUTION_M)
    scale = min(1.0, MAX_OUTPUT_PX / max(width, height, 1))
    return max(1, round(width * scale)), max(1, round(height * scale))


def _blank_outside(image: np.ndarray, area: AreaLike) -> np.ndarray:
    """Make RGB pixels outside the polygon transparent.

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
    opaque = 255 if np.issubdtype(image.dtype, np.integer) else 1
    alpha = np.where(inside, opaque, 0).astype(image.dtype)
    return np.dstack([image, alpha])


def _as_index_2d(raw: np.ndarray, index: str) -> np.ndarray:
    if raw.size == 0:
        return raw
    data = normalize(raw, index)
    return data[..., 0] if data.ndim == 3 else data


def _as_cube(image: np.ndarray) -> dict[str, np.ndarray] | None:
    if np.all(np.isnan(image[..., 0])):
        return None
    return {name: image[..., band] for band, name in enumerate(CUBE_LAYERS)}


class SentinelClient:
    """Imagery source backed by the Process API and an optional disk cache."""

    def __init__(
        self,
        config: SHConfig,
        cache: RasterCache | None = None,
        budget: UnitBudget | None = None,
    ) -> None:
        self._config = config
        self._cache = cache
        self._budget = budget
        self._session: SentinelHubSession | None = None

    @classmethod
    def from_env(cls, budget: UnitBudget | None = None) -> SentinelClient:
        """Build a client from the environment.

        Raises:
            ConfigurationError: If a credential is missing or a cache setting is invalid.
        """
        # Loads the .env file, which may also hold the cache settings.
        config = get_sentinel_hub_config()
        return cls(config, RasterCache.from_env(), budget)

    @classmethod
    def for_credentials(cls, credentials: Credentials) -> SentinelClient:
        """Build a client that spends the units of the given account."""
        return cls(credentials.to_config(), RasterCache.from_env())

    def verify(self) -> None:
        """Request a token to check the credentials.

        Raises:
            oauthlib.oauth2.OAuth2Error: If the provider rejects them.
        """
        self._authenticate()

    def _authenticate(self) -> SentinelHubSession:
        # sentinelhub shares sessions between clients by client id alone, without comparing the
        # secret, so relying on it would let a visitor use another account's session.
        if self._session is None:
            self._session = SentinelHubSession(self._config)
        return self._session

    def fetch_image(self, area: AreaLike, start: date, end: date, mode: str) -> np.ndarray:
        """Run the evalscript registered for ``mode``.

        Returns:
            An ``(H, W)`` or ``(H, W, C)`` array, or an empty array when nothing is returned.

        Raises:
            ValueError: If ``mode`` is unknown.
        """
        (raster,) = self._download(area, [(start, end, get_evalscript(mode))])
        return _blank_outside(raster, area)

    def fetch_indices(self, area: AreaLike, queries: Sequence[IndexQuery]) -> list[np.ndarray]:
        """Fetch several index rasters concurrently and clean them with :func:`normalize`."""
        jobs = [(q.start, q.end, get_evalscript(q.index)) for q in queries]
        rasters = self._download(area, jobs)
        return [
            _as_index_2d(raster, query.index)
            for raster, query in zip(rasters, queries, strict=True)
        ]

    def _download(
        self,
        area: AreaLike,
        jobs: Sequence[tuple[date, date, str]],
    ) -> list[np.ndarray]:
        """Resolve ``(start, end, evalscript)`` jobs, requesting only cache misses.

        Raises:
            QuotaExceededError: If the misses do not fit in the daily unit budget.
        """
        downloads = [self._request(area, *job).download_list[0] for job in jobs]
        keys = [cache_key({"url": d.url, "body": d.post_values}) for d in downloads]
        rasters: dict[int, np.ndarray] = {}
        if self._cache is not None:
            for i, (_, end, _) in enumerate(jobs):
                cached = self._cache.get(keys[i], end)
                if cached is not None:
                    rasters[i] = cached

        missing = [i for i in range(len(jobs)) if i not in rasters]
        if missing:
            if self._budget is not None:
                size = output_size(area)
                self._budget.spend(
                    sum(estimate_units(jobs[i][2], size, *jobs[i][:2]) for i in missing)
                )
            client = SentinelHubDownloadClient(session=self._authenticate(), config=self._config)
            results = client.download(
                [downloads[i] for i in missing], max_threads=MAX_PARALLEL_REQUESTS
            )
            for i, result in zip(missing, results, strict=True):
                rasters[i] = np.asarray(result)
                if self._cache is not None:
                    self._cache.put(keys[i], rasters[i])
        return [rasters[i] for i in range(len(jobs))]

    def _request(
        self,
        area: AreaLike,
        start: date,
        end: date,
        evalscript: str,
    ) -> SentinelHubRequest:
        bbox, geometry = _spatial_args(area)
        return SentinelHubRequest(
            evalscript=evalscript,
            input_data=[
                SentinelHubRequest.input_data(
                    data_collection=_COLLECTIONS[self._config.sh_base_url],
                    time_interval=(start.isoformat(), end.isoformat()),
                )
            ],
            responses=[SentinelHubRequest.output_response("default", MimeType.TIFF)],
            size=output_size(area),
            config=self._config,
            bbox=bbox,
            geometry=geometry,
        )

    def fetch_cubes(
        self, area: AreaLike, targets: Sequence[date]
    ) -> list[dict[str, np.ndarray] | None]:
        """Fetch one cloud-masked multi-index cube per target date concurrently.

        Each pixel takes its most recent clear observation within :data:`CUBE_LOOKBACK_DAYS`
        before the target; pixels without one are NaN.

        Returns:
            Arrays keyed by :data:`CUBE_LAYERS` for each target, or ``None`` where no pixel has a
            clear observation.
        """
        lookback = timedelta(days=CUBE_LOOKBACK_DAYS)
        jobs = [(target - lookback, target, CUBE_EVALSCRIPT) for target in targets]
        return [_as_cube(image) for image in self._download(area, jobs)]
