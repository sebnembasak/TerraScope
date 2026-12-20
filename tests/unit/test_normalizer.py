from __future__ import annotations

import warnings

import numpy as np
import pytest

from utils.normalizer import INDEX_RANGES, normalize, normalize_msi, normalize_nbr


def test_single_outlier_does_not_rescale_image() -> None:
    rng = np.random.default_rng(0)
    evi = rng.uniform(0.2, 0.6, (100, 100)).astype(np.float32)
    evi[0, 0] = 300.0

    result = normalize(evi, "evi")

    assert result[0, 0] == pytest.approx(1.0)
    assert float(np.nanmean(result)) == pytest.approx(0.4, abs=0.01)


@pytest.mark.parametrize(("index", "bounds"), sorted(INDEX_RANGES.items()))
def test_values_are_clipped_to_index_range(index: str, bounds: tuple[float, float]) -> None:
    low, high = bounds
    data = np.array([low - 5.0, (low + high) / 2, high + 5.0])

    result = normalize(data, index)

    np.testing.assert_allclose(result, [low, (low + high) / 2, high])


def test_non_finite_values_become_nan() -> None:
    result = normalize(np.array([np.inf, -np.inf, np.nan, 0.5]), "ndvi")

    assert np.isnan(result[:3]).all()
    assert result[3] == pytest.approx(0.5)


def test_all_nan_input_is_returned_without_warnings() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = normalize(np.full((4, 4), np.nan), "ndmi")

    assert np.isnan(result).all()


def test_output_is_float32_copy() -> None:
    data = np.array([0.1, 0.2], dtype=np.float64)

    result = normalize(data, "ndre")

    assert result.dtype == np.float32
    assert result is not data


def test_index_name_is_case_insensitive() -> None:
    np.testing.assert_allclose(normalize([2.0], "NDVI"), [1.0])


def test_unknown_index_raises() -> None:
    with pytest.raises(ValueError, match="Unknown index"):
        normalize([0.1], "savi")


def test_named_wrappers_match_generic_function() -> None:
    data = np.array([-3.0, 0.4, 5.0])

    np.testing.assert_array_equal(normalize_nbr(data), normalize(data, "nbr"))
    np.testing.assert_array_equal(normalize_msi(data), normalize(data, "msi"))
