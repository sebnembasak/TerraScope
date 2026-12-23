import pytest

from analyses.time_series import detect_declines, detect_trend

NAN = float("nan")


def test_lasting_drop_is_reported_once():
    declines = detect_declines([0.6, 0.6, 0.2, 0.2])

    assert [i for i, _ in declines] == [2]
    assert declines[0][1] == pytest.approx(-0.4)


def test_small_changes_and_growth_are_not_declines():
    assert detect_declines([0.6, 0.6, 0.61, 0.55, 0.9]) == []


def test_decline_is_measured_across_cloudy_periods():
    assert [i for i, _ in detect_declines([0.7, NAN, 0.4])] == [2]


@pytest.mark.parametrize("series", [[], [0.5], [NAN, NAN]])
def test_short_series_have_no_decline_or_trend(series):
    assert detect_declines(series) == []
    assert detect_trend(series) == 0.0
