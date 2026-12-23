from datetime import date

import numpy as np
import pytest

from analyses.time_series import detect_declines, detect_trend
from services import agricultural_analysis_service
from services.agricultural_analysis_service import (
    AnalysisService,
    _time_series_section,
    generate_advanced_recommendations,
)

NAN = float("nan")
DATES = [date(2025, 4, 30), date(2025, 5, 31), date(2025, 6, 30)]
BBOX = [32.45, 37.85, 32.46, 37.86]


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


def test_section_describes_chart_gaps_and_declines():
    html = _time_series_section(DATES, [0.7, NAN, 0.4], [0.5, NAN, 0.3])

    assert "data:image/png;base64," in html
    assert "31.05.2025: veri yok" in html
    assert "NDVI 0.30 düştü" in html


def test_section_without_enough_clear_periods_has_no_chart():
    html = _time_series_section(DATES, [0.7, NAN, NAN], [0.5, NAN, NAN])

    assert "<img" not in html
    assert "en az iki dönemde" in html


@pytest.mark.parametrize(
    ("slope", "expected"),
    [(-0.05, "ortalama -0.050"), (0.05, "ortalama +0.050"), (0.005, "Sabit Trend")],
)
def test_trend_is_reported_in_ndvi_units(slope, expected):
    (text,) = generate_advanced_recommendations({}, slope)

    assert expected in text
    assert "%" not in text


def test_report_plots_period_means_in_order(monkeypatch):
    captured = {}

    def fake_plot(dates, series, declines=()):
        captured.update(dates=dates, series=series, declines=declines)
        return "chart"

    def fake_fetch(self, bbox, queries):
        months = {"04": 0.6, "05": 0.7, "06": 0.3}
        return [
            np.full((4, 4), months[q.end_date[5:7]] - (0.1 if q.index == "evi" else 0))
            for q in queries
        ]

    monkeypatch.setattr(agricultural_analysis_service, "plot_index_series", fake_plot)
    monkeypatch.setattr(agricultural_analysis_service, "series_windows", lambda *_: WINDOWS)
    monkeypatch.setattr(AnalysisService, "fetch_indices", fake_fetch)

    html = AnalysisService().analyze(BBOX, "2025-04-01", "2025-06-30")

    assert "base64,chart" in html
    assert captured["dates"] == DATES
    assert captured["series"]["NDVI"] == pytest.approx([0.6, 0.7, 0.3])
    assert captured["series"]["EVI"] == pytest.approx([0.5, 0.6, 0.2])
    assert captured["declines"] == [2]


WINDOWS = [(day.replace(day=1), day) for day in DATES]
