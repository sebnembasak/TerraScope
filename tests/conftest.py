from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import date

import numpy as np
import pytest
from flask import Flask
from flask.testing import FlaskClient

from terrascope.app import create_app
from terrascope.core.area import AreaLike
from terrascope.core.imagery import IndexQuery


class FakeImagery:
    """Imagery source that serves the rasters a test assigns and records the requests."""

    def __init__(self) -> None:
        self.index: Callable[[IndexQuery], np.ndarray] | None = None
        self.image: np.ndarray | None = None
        self.cube: dict[str, np.ndarray] | None = None
        self.cubes_by_year: dict[int, dict[str, np.ndarray] | None] = {}
        self.cube_targets: list[date] = []
        self.areas: list[AreaLike] = []
        self.modes: list[str] = []

    def fetch_image(self, area: AreaLike, start: date, end: date, mode: str) -> np.ndarray:
        assert self.image is not None, "the test assigned no image"
        self.areas.append(area)
        self.modes.append(mode)
        return self.image

    def fetch_indices(self, area: AreaLike, queries: Sequence[IndexQuery]) -> list[np.ndarray]:
        assert self.index is not None, "the test assigned no index rasters"
        self.areas.append(area)
        return [self.index(query) for query in queries]

    def fetch_cubes(
        self, area: AreaLike, targets: Sequence[date]
    ) -> list[dict[str, np.ndarray] | None]:
        self.areas.append(area)
        self.cube_targets = list(targets)
        return [self.cubes_by_year.get(target.year, self.cube) for target in targets]


@pytest.fixture
def imagery() -> FakeImagery:
    return FakeImagery()


@pytest.fixture
def app(imagery: FakeImagery) -> Flask:
    return create_app(env="testing", imagery=imagery)


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()
