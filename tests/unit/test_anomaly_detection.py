from __future__ import annotations

import numpy as np
import pytest

from terrascope.analyses.anomaly_detection import (
    detect_anomalies_isoforest,
    detect_anomalies_kmeans,
    detect_anomalies_threshold,
    robust_zscore,
)

SHAPE = (100, 100)


@pytest.fixture
def unchanged() -> np.ndarray:
    return np.random.default_rng(0).normal(0.0, 0.01, SHAPE)


@pytest.fixture
def half_collapsed(unchanged: np.ndarray) -> np.ndarray:
    diff = unchanged.copy()
    diff[: SHAPE[0] // 2] -= 0.5
    return diff


@pytest.fixture
def half_improved(unchanged: np.ndarray) -> np.ndarray:
    diff = unchanged.copy()
    diff[: SHAPE[0] // 2] += 0.5
    return diff


def test_threshold_flags_nothing_when_unchanged(unchanged: np.ndarray) -> None:
    assert detect_anomalies_threshold(unchanged).mean() == 0.0


def test_threshold_flags_collapsed_area(half_collapsed: np.ndarray) -> None:
    assert detect_anomalies_threshold(half_collapsed).mean() == pytest.approx(0.5)


def test_threshold_ignores_improvement(half_improved: np.ndarray) -> None:
    assert detect_anomalies_threshold(half_improved).sum() == 0


def test_threshold_with_robust_z_requires_both_criteria() -> None:
    diff = np.random.default_rng(1).normal(-0.10, 0.10, SHAPE)
    diff[0, 0] = -0.6
    diff[0, 1] = -0.16

    plain = detect_anomalies_threshold(diff)
    combined = detect_anomalies_threshold(diff, z_threshold=-2.0)

    assert combined[0, 0] == 1
    assert plain[0, 1] == 1
    assert combined[0, 1] == 0
    assert combined.sum() < plain.sum()


def test_threshold_treats_invalid_pixels_as_normal() -> None:
    diff = np.full(SHAPE, -0.5)
    diff[0, 0] = np.nan
    diff[0, 1] = -np.inf

    mask = detect_anomalies_threshold(diff)

    assert mask.shape == SHAPE
    assert mask[0, 0] == 0
    assert mask[0, 1] == 0
    assert mask.sum() == diff.size - 2


def test_kmeans_flags_nothing_when_unchanged(unchanged: np.ndarray) -> None:
    assert detect_anomalies_kmeans(unchanged).sum() == 0


def test_kmeans_flags_collapsed_area(half_collapsed: np.ndarray) -> None:
    assert detect_anomalies_kmeans(half_collapsed).mean() == pytest.approx(0.5)


def test_kmeans_ignores_improvement(half_improved: np.ndarray) -> None:
    assert detect_anomalies_kmeans(half_improved).sum() == 0


def test_isoforest_negative_direction_ignores_improvement(half_improved: np.ndarray) -> None:
    mask = detect_anomalies_isoforest(half_improved, contamination=0.1, direction="negative")
    assert mask[: SHAPE[0] // 2].sum() == 0


def test_isoforest_handles_all_invalid_input() -> None:
    mask = detect_anomalies_isoforest(np.full(SHAPE, np.nan))
    assert mask.shape == SHAPE
    assert mask.sum() == 0


def test_robust_zscore_is_zero_for_constant_values() -> None:
    assert np.all(robust_zscore(np.ones(10)) == 0)
