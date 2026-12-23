from datetime import date

import pytest

from terrascope.core.unit_budget import UnitBudget, estimate_units
from terrascope.evalscripts.registry import get_evalscript
from terrascope.utils.errors import QuotaExceededError

DAY = date(2025, 6, 1)


def test_estimate_counts_bands_depth_and_acquisitions():
    # NDVI reads B04, B8A and SCL, returns 32-bit values and sees 5 acquisitions in 10 days.
    units = estimate_units(get_evalscript("ndvi"), (512, 512), DAY, date(2025, 6, 10))

    assert units == pytest.approx(1 * 1 * 2 * 5)


def test_estimate_without_orbit_mosaicking_ignores_the_period():
    script = get_evalscript("true_color")

    assert estimate_units(script, (512, 512), DAY, date(2025, 9, 1)) == pytest.approx(1)


def test_small_areas_have_a_minimum_cost():
    script = get_evalscript("true_color")

    assert estimate_units(script, (1, 1), DAY, DAY) == pytest.approx(0.01)


def test_budget_refuses_what_does_not_fit_and_resets_daily():
    today = DAY
    budget = UnitBudget(10, today=lambda: today)
    budget.spend(8)

    with pytest.raises(QuotaExceededError, match="yarın"):
        budget.spend(3)
    budget.spend(2)

    today = date(2025, 6, 2)
    budget.spend(10)


def test_request_larger_than_the_whole_budget_suggests_a_smaller_area():
    with pytest.raises(QuotaExceededError, match="küçük bir alan"):
        UnitBudget(10).spend(11)
