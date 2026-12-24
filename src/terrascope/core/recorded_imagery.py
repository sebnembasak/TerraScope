"""Imagery that was recorded once and is replayed without a provider."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from pathlib import Path

import numpy as np

from terrascope.core.area import AreaLike
from terrascope.core.imagery import ImagerySource, IndexQuery


def _image_key(start: date, end: date, mode: str) -> str:
    return f"image_{mode}_{start}_{end}"


def _index_key(query: IndexQuery) -> str:
    return f"index_{query.index}_{query.start}_{query.end}"


def _cube_key(target: date, index: str) -> str:
    return f"cube_{target}_{index}"


class ImageryRecorder:
    """Passes requests on to another source and keeps the answers."""

    def __init__(self, source: ImagerySource) -> None:
        self._source = source
        self._rasters: dict[str, np.ndarray] = {}

    def fetch_image(self, area: AreaLike, start: date, end: date, mode: str) -> np.ndarray:
        image = self._source.fetch_image(area, start, end, mode)
        self._rasters[_image_key(start, end, mode)] = image
        return image

    def fetch_indices(self, area: AreaLike, queries: Sequence[IndexQuery]) -> list[np.ndarray]:
        rasters = self._source.fetch_indices(area, queries)
        for query, raster in zip(queries, rasters, strict=True):
            self._rasters[_index_key(query)] = raster
        return rasters

    def fetch_cubes(
        self, area: AreaLike, targets: Sequence[date]
    ) -> list[dict[str, np.ndarray] | None]:
        cubes = self._source.fetch_cubes(area, targets)
        for target, cube in zip(targets, cubes, strict=True):
            for index, raster in (cube or {}).items():
                self._rasters[_cube_key(target, index)] = raster
        return cubes

    def save(self, path: Path) -> None:
        """Write the rasters. Half precision keeps three decimals of an index."""
        np.savez_compressed(
            path,
            allow_pickle=False,
            **{
                key: raster.astype(np.float16) if raster.dtype.kind == "f" else raster
                for key, raster in self._rasters.items()
            },
        )


class RecordedImagery:
    """Imagery source that answers only the requests in a recording."""

    def __init__(self, path: Path) -> None:
        with np.load(path, allow_pickle=False) as recording:
            self._rasters = {
                key: raster.astype(np.float32) if raster.dtype.kind == "f" else raster
                for key, raster in recording.items()
            }

    def fetch_image(self, area: AreaLike, start: date, end: date, mode: str) -> np.ndarray:
        return self._rasters[_image_key(start, end, mode)]

    def fetch_indices(self, area: AreaLike, queries: Sequence[IndexQuery]) -> list[np.ndarray]:
        return [self._rasters[_index_key(query)] for query in queries]

    def fetch_cubes(
        self, area: AreaLike, targets: Sequence[date]
    ) -> list[dict[str, np.ndarray] | None]:
        return [self._cube(target) for target in targets]

    def _cube(self, target: date) -> dict[str, np.ndarray] | None:
        prefix = _cube_key(target, "")
        cube = {
            key.removeprefix(prefix): raster
            for key, raster in self._rasters.items()
            if key.startswith(prefix)
        }
        return cube or None
