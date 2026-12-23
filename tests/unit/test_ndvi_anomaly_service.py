from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import astuple

import numpy as np
import pytest

from services import ndvi_anomaly_service as service
from services.ndvi_anomaly_service import ChangeStats
from services.results import CommentedResult
from utils.errors import InvalidRequestError, NoDataError

SHAPE = (60, 60)
BBOX = (32.40, 37.80, 32.45, 37.85)
PERIODS = ("2025-05-01", "2025-05-15", "2025-07-01", "2025-07-15")


@pytest.fixture(autouse=True)
def _stub_plots(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(service, "save_heatmap_base64", lambda *_args, **_kwargs: "img")
    monkeypatch.setattr(service, "save_histogram_base64", lambda *_args, **_kwargs: "img")


@pytest.fixture
def stub_ndvi(monkeypatch: pytest.MonkeyPatch) -> Callable[[np.ndarray, np.ndarray], None]:
    def install(earlier: np.ndarray, later: np.ndarray) -> None:
        responses = iter([earlier, later])
        monkeypatch.setattr(service, "fetch_index", lambda *_args: next(responses))

    return install


def _baseline() -> np.ndarray:
    return 0.6 + np.random.default_rng(0).normal(0.0, 0.01, SHAPE)


def _run(
    method: str = "threshold", contamination: float | None = 0.02
) -> CommentedResult[ChangeStats]:
    return service.ndvi_anomaly_analysis(BBOX, *PERIODS, method, contamination)


def test_unchanged_field_has_no_anomalies(stub_ndvi: Callable) -> None:
    earlier = _baseline()
    stub_ndvi(earlier, earlier + np.random.default_rng(1).normal(0.0, 0.01, SHAPE))

    result = _run()

    assert result.stats.anomaly_ratio_percent == 0.0
    assert "DÜŞÜK RİSK" in result.commentary


def test_half_collapsed_field_is_flagged(stub_ndvi: Callable) -> None:
    earlier = _baseline()
    later = earlier.copy()
    later[: SHAPE[0] // 2] -= 0.5
    stub_ndvi(earlier, later)

    result = _run()

    assert result.stats.anomaly_ratio_percent == pytest.approx(50.0)
    assert "YÜKSEK RİSK" in result.commentary


def test_improvement_is_not_an_anomaly(stub_ndvi: Callable) -> None:
    earlier = _baseline()
    stub_ndvi(earlier, earlier + 0.3)

    result = _run()

    assert result.stats.anomaly_ratio_percent == 0.0
    assert result.stats.positive_change_percent == 100.0
    assert "%%" not in result.commentary


def test_stats_are_finite(stub_ndvi: Callable) -> None:
    earlier = _baseline()
    later = earlier.copy()
    later[0, :10] = np.nan
    later[1, :10] = np.inf
    stub_ndvi(earlier, later)

    stats = _run().stats

    assert all(math.isfinite(value) for value in astuple(stats))
    assert stats.valid_pixel_count == SHAPE[0] * SHAPE[1] - 20


@pytest.mark.parametrize(
    ("earlier", "later"),
    [
        (np.array([]), np.zeros(SHAPE)),
        (np.zeros(SHAPE), np.zeros((10, 10))),
        (np.full(SHAPE, np.nan), np.full(SHAPE, np.nan)),
    ],
    ids=["empty", "shape-mismatch", "all-invalid"],
)
def test_unusable_imagery_raises_no_data(
    stub_ndvi: Callable, earlier: np.ndarray, later: np.ndarray
) -> None:
    stub_ndvi(earlier, later)
    with pytest.raises(NoDataError):
        _run()


def test_unknown_method_is_rejected() -> None:
    with pytest.raises(InvalidRequestError):
        _run(method="magic")


@pytest.mark.parametrize("contamination", [0.0, 0.6, -0.1])
def test_out_of_range_contamination_is_rejected(contamination: float) -> None:
    with pytest.raises(InvalidRequestError):
        _run(method="isoforest", contamination=contamination)


@pytest.mark.parametrize("method", ["kmeans", "isoforest"])
def test_optional_methods_ignore_improvement(stub_ndvi: Callable, method: str) -> None:
    earlier = _baseline()
    later = earlier.copy()
    later[: SHAPE[0] // 2] += 0.5
    stub_ndvi(earlier, later)

    result = _run(method=method, contamination=None)

    assert result.stats.anomaly_ratio_percent <= 2.0
