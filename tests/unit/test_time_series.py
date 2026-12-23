import pytest

from terrascope.analyses.time_series import detect_declines, detect_trend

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
    assert detect_trend(series) is None


@pytest.mark.parametrize(
    ("series", "start", "change"),
    [
        ([0.28, 0.33, 0.49, 0.58, 0.585, 0.47], 4, -0.115),
        ([0.3, 0.4, 0.5], 0, 0.2),
        ([0.6, 0.3, 0.55], 1, 0.25),
        ([0.3, 0.6, 0.7, 0.695], 0, 0.395),
        ([0.5, 0.8, 0.49, 0.495], 1, -0.305),
        ([0.3, 0.7, 0.7, 0.5], 2, -0.2),
        ([0.3, 0.7, NAN, 0.5, NAN], 1, -0.2),
    ],
)
def test_trend_starts_at_the_latest_turning_point(series, start, change):
    trend = detect_trend(series)

    assert trend.start == start
    assert trend.change == pytest.approx(change)


def test_small_fluctuations_are_not_a_trend():
    assert detect_trend([0.6, 0.605, 0.598, 0.6]) is None
