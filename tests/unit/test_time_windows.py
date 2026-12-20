from datetime import date
from itertools import pairwise

import numpy as np
import pytest

from analyses.time_windows import MIN_WINDOW_DAYS, lookback_window, series_windows
from services import agricultural_analysis_service, yield_forecast_service
from services.agricultural_analysis_service import _clear_mean


def _assert_contiguous(windows, start, end):
    assert windows[0][0] == start
    assert windows[-1][1] == end
    for (_, last), (first, _) in pairwise(windows):
        assert (first - last).days == 1


def test_season_is_split_into_six_contiguous_windows():
    start, end = date(2025, 4, 1), date(2025, 9, 30)

    windows = series_windows(start, end)

    assert len(windows) == 6
    _assert_contiguous(windows, start, end)
    assert all((last - first).days + 1 >= MIN_WINDOW_DAYS for first, last in windows)


def test_short_range_yields_fewer_windows_of_minimum_length():
    start, end = date(2025, 6, 1), date(2025, 6, 30)

    windows = series_windows(start, end)

    assert len(windows) == 3
    _assert_contiguous(windows, start, end)
    assert all((last - first).days + 1 == 10 for first, last in windows)


def test_range_shorter_than_minimum_is_one_window():
    assert series_windows(date(2025, 6, 1), date(2025, 6, 4)) == [
        (date(2025, 6, 1), date(2025, 6, 4))
    ]


def test_single_day_range_is_one_window():
    day = date(2025, 6, 1)
    assert series_windows(day, day) == [(day, day)]


def test_reversed_range_raises():
    with pytest.raises(ValueError):
        series_windows(date(2025, 6, 2), date(2025, 6, 1))


def test_lookback_window_ends_on_target():
    assert lookback_window(date(2025, 6, 15), days=15) == (date(2025, 6, 1), date(2025, 6, 15))


def test_clear_mean_ignores_masked_pixels():
    data = np.array([[0.2, 0.4], [np.nan, 0.6]])
    assert _clear_mean(data) == pytest.approx(0.4)


def test_clear_mean_is_nan_when_mostly_cloudy():
    data = np.array([[0.2, np.nan], [np.nan, np.nan]])
    assert np.isnan(_clear_mean(data))


def test_time_series_requests_windows_instead_of_single_days(monkeypatch):
    requests = []

    def fake_fetch(self, bbox, queries):
        requests.extend((q.start_date, q.end_date, q.index) for q in queries)
        return [np.full((4, 4), 0.5) for _ in queries]

    monkeypatch.setattr(agricultural_analysis_service.AnalysisService, "fetch_indices", fake_fetch)

    agricultural_analysis_service.AnalysisService().analyze(
        [32.45, 37.85, 32.50, 37.89], "2025-04-01", "2025-09-30"
    )

    series = [(s, e) for s, e, index in requests if index == "ndvi"]
    assert len(series) == 6
    assert all(s != e for s, e in series)
    assert series[0][0] == "2025-04-01"
    assert series[-1][1] == "2025-09-30"
    assert requests[-1] == ("2025-04-01", "2025-09-30", "max_ndvi")
    assert len(requests) == 13


def test_yield_gap_uses_lookback_and_historical_maximum(monkeypatch):
    requests = []

    def fake_fetch(self, bbox, queries):
        requests.extend((q.start_date, q.end_date, q.index) for q in queries)
        return [np.full((4, 4), 0.8 if q.index == "max_ndvi" else 0.6) for q in queries]

    monkeypatch.setattr(yield_forecast_service.YieldForecastService, "fetch_indices", fake_fetch)

    result = yield_forecast_service.YieldForecastService().analyze_yield_gap(
        [32.45, 37.85, 32.50, 37.89], "2025-06-15", "2024-04-01", "2024-09-30"
    )

    assert requests == [
        ("2025-06-01", "2025-06-15", "ndvi"),
        ("2024-04-01", "2024-09-30", "max_ndvi"),
    ]
    assert result["mean_yield_gap_percent"] == pytest.approx(25.0)
