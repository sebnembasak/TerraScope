from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import astuple
from datetime import date
from typing import Any

import numpy as np
import pytest

from terrascope.services import ndvi_anomaly_service as service
from terrascope.services.ndvi_anomaly_service import ChangeStats, NdviAnomalyService
from terrascope.services.results import CommentedResult
from terrascope.utils.errors import InvalidRequestError, NoDataError

SHAPE = (60, 60)
BBOX = (32.40, 37.80, 32.45, 37.85)
PERIODS = (date(2025, 5, 1), date(2025, 5, 15), date(2025, 7, 1), date(2025, 7, 15))


@pytest.fixture(autouse=True)
def _stub_plots(monkeypatch: pytest.MonkeyPatch) -> None:
    for chart in ("class_map", "difference_map", "histogram"):
        monkeypatch.setattr(service, chart, lambda *_args, **_kwargs: "img")


@pytest.fixture
def run(imagery: Any) -> Callable[..., CommentedResult[ChangeStats]]:
    """Compare two NDVI rasters served as the earlier and the later period."""

    def compare(
        earlier: np.ndarray,
        later: np.ndarray,
        method: str = "threshold",
        contamination: float | None = 0.02,
    ) -> CommentedResult[ChangeStats]:
        imagery.index = lambda query: earlier if query.start == PERIODS[0] else later
        return NdviAnomalyService(imagery).analyze(BBOX, *PERIODS, method, contamination)

    return compare


def _baseline() -> np.ndarray:
    return 0.6 + np.random.default_rng(0).normal(0.0, 0.01, SHAPE)


def test_unchanged_field_has_no_anomalies(run: Callable) -> None:
    earlier = _baseline()

    result = run(earlier, earlier + np.random.default_rng(1).normal(0.0, 0.01, SHAPE))

    assert result.stats.anomaly_ratio_percent == 0.0
    assert "en az 0.15 düşen alan: %0.00" in result.commentary


def test_half_collapsed_field_is_flagged(run: Callable) -> None:
    earlier = _baseline()
    later = earlier.copy()
    later[: SHAPE[0] // 2] -= 0.5

    result = run(earlier, later)

    assert result.stats.anomaly_ratio_percent == pytest.approx(50.0)
    assert "en az 0.15 düşen alan: %50.00" in result.commentary
    assert "RİSK" not in result.commentary


def test_improvement_is_not_an_anomaly(run: Callable) -> None:
    earlier = _baseline()

    result = run(earlier, earlier + 0.3)

    assert result.stats.anomaly_ratio_percent == 0.0
    assert result.stats.positive_change_percent == 100.0
    assert "%%" not in result.commentary


def test_stats_are_finite(run: Callable) -> None:
    earlier = _baseline()
    later = earlier.copy()
    later[0, :10] = np.nan
    later[1, :10] = np.inf

    stats = run(earlier, later).stats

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
    run: Callable, earlier: np.ndarray, later: np.ndarray
) -> None:
    with pytest.raises(NoDataError):
        run(earlier, later)


def test_unknown_method_is_rejected(run: Callable) -> None:
    with pytest.raises(InvalidRequestError):
        run(_baseline(), _baseline(), method="magic")


@pytest.mark.parametrize("contamination", [0.0, 0.6, -0.1])
def test_out_of_range_contamination_is_rejected(run: Callable, contamination: float) -> None:
    with pytest.raises(InvalidRequestError):
        run(_baseline(), _baseline(), method="isoforest", contamination=contamination)


@pytest.mark.parametrize("method", ["kmeans", "isoforest"])
def test_optional_methods_ignore_improvement(run: Callable, method: str) -> None:
    earlier = _baseline()
    later = earlier.copy()
    later[: SHAPE[0] // 2] += 0.5

    result = run(earlier, later, method=method, contamination=None)

    assert result.stats.anomaly_ratio_percent <= 2.0


def test_sensitivity_based_share_is_not_presented_as_a_finding(run: Callable) -> None:
    commentary = run(_baseline(), _baseline() - 0.5, method="isoforest").commentary

    assert "seçtiğiniz hassasiyet belirler" in commentary
    assert "0.15" not in commentary
