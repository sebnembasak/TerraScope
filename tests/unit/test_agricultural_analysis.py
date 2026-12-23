from datetime import date

import numpy as np
import pytest

from config.thresholds import NDVI_CLASSES
from services import agricultural_analysis_service as service
from services.agricultural_analysis_service import (
    AgriculturalAnalysisService,
    build_recommendations,
    health_grade,
    summarize_index,
)
from utils.errors import NoDataError

NAN = float("nan")
PAYLOAD = {
    "bbox": [32.45, 37.85, 32.46, 37.86],
    "start_date": "2025-04-01",
    "end_date": "2025-06-30",
}
DATES = [date(2025, 4, 30), date(2025, 5, 31), date(2025, 6, 30)]


@pytest.fixture
def analyse(monkeypatch, client):
    """Post an analysis whose monthly NDVI means are given; EVI is 0.1 lower."""

    def run(*ndvi_means, status=200):
        by_end = dict(zip([day.isoformat() for day in DATES], ndvi_means, strict=True))

        def fake_fetch(self, area, queries):
            season_max = max((m for m in ndvi_means if np.isfinite(m)), default=NAN)
            values = {
                "ndvi": lambda end: by_end[end],
                "evi": lambda end: by_end[end] - 0.1,
                "max_ndvi": lambda _: season_max,
            }
            return [np.full((4, 4), values[q.index](q.end_date)) for q in queries]

        windows = [(day.replace(day=1), day) for day in DATES]
        monkeypatch.setattr(service, "series_windows", lambda *_: windows)
        monkeypatch.setattr(AgriculturalAnalysisService, "fetch_indices", fake_fetch)
        response = client.post("/agricultural_analysis", json=PAYLOAD)
        assert response.status_code == status
        return response.get_json()

    return run


@pytest.mark.parametrize("dtype", [np.float32, np.float64])
def test_class_shares_follow_upper_bounds_and_skip_clouds(dtype):
    raster = np.array([[0.2, 0.21, 0.5], [0.9, 1.0, NAN]], dtype=dtype)

    summary = summarize_index(raster, NDVI_CLASSES)

    assert [item.percent for item in summary.classes] == pytest.approx([20, 20, 20, 40])
    assert summary.classes[0].lower is None
    assert summary.max == 1.0


@pytest.mark.parametrize(
    ("mean", "letter"), [(0.6, "A+"), (0.45, "A"), (0.3, "B"), (0.15, "C"), (0.14, "D")]
)
def test_grade_bounds(mean, letter):
    assert health_grade(mean).letter == letter


def test_large_bare_share_asks_for_a_field_check():
    assert len(build_recommendations(20, None, 3)) == 1
    assert "%20.1" in build_recommendations(20.1, None, 3)[1]


@pytest.mark.parametrize(
    ("means", "expected"),
    [
        ((0.3, 0.6, 0.45), "31.05.2025 tarihinde biten dönemde en yüksek değerindeydi (0.60)"),
        ((0.6, 0.3, 0.5), "31.05.2025 tarihinde biten dönemde en düşük değerindeydi (0.30)"),
        ((0.5, 0.5, 0.5), "belirgin bir artış veya düşüş eğilimi göstermiyor"),
        ((NAN, NAN, 0.5), "en az iki bulutsuz dönem gerekir"),
    ],
)
def test_first_recommendation_describes_where_the_season_is_heading(analyse, means, expected):
    assert expected in analyse(*means)["stats"]["recommendations"][0]


@pytest.mark.parametrize(("latest", "growing"), [(-0.03, False), (0.5, True)])
def test_rise_over_water_or_bare_soil_is_not_called_growth(analyse, latest, growing):
    text = analyse(-0.14, -0.1, latest)["stats"]["recommendations"][0]

    assert "yükseldi" in text
    assert ("gelişiyor" in text) is growing


def test_report_shows_series_and_decline(analyse):
    body = analyse(0.6, 0.7, 0.3)
    stats = body["stats"]

    assert [p["end"] for p in stats["periods"]] == [d.isoformat() for d in DATES]
    assert [p["ndvi"] for p in stats["periods"]] == pytest.approx([0.6, 0.7, 0.3])
    assert [p["evi"] for p in stats["periods"]] == pytest.approx([0.5, 0.6, 0.2])
    assert stats["declines"] == [{"end": "2025-06-30", "change": pytest.approx(-0.4)}]
    assert stats["ndvi_grade"]["letter"] == "B"
    assert "30.06.2025 tarihinde biten dönemde NDVI 0.40 düştü" in body["report_html"]
    assert body["report_html"].count("data:image/png;base64,") == 7


def test_cloudy_period_is_reported_as_missing(analyse):
    body = analyse(0.7, NAN, 0.4)

    assert body["stats"]["periods"][1] == {"end": "2025-05-31", "ndvi": None, "evi": None}
    assert "31.05.2025: veri yok" in body["report_html"]


def test_cloudy_last_period_falls_back_to_the_latest_clear_one(analyse):
    body = analyse(0.5, 0.7, NAN)

    assert body["stats"]["latest_clear_end"] == "2025-05-31"
    assert body["stats"]["ndvi_grade"]["letter"] == "A+"
    assert "31.05.2025 tarihinde biten döneme aittir" in body["report_html"]
    assert "güncel durum farklı olabilir" in body["report_html"]


def test_clear_last_period_has_no_staleness_warning(analyse):
    body = analyse(0.5, 0.7, 0.7)

    assert body["stats"]["latest_clear_end"] == "2025-06-30"
    assert "güncel durum farklı olabilir" not in body["report_html"]


def test_fully_cloudy_range_is_an_error_instead_of_a_grade(analyse):
    body = analyse(NAN, NAN, NAN, status=NoDataError.status_code)

    assert "bulutsuz" in body["error"]


def test_single_clear_period_has_no_series_chart(analyse):
    html = analyse(NAN, NAN, 0.4)["report_html"]

    assert "en az iki dönemde" in html
    assert html.count("data:image/png;base64,") == 6


def test_evi_is_not_graded_on_the_ndvi_scale(analyse):
    body = analyse(0.6, 0.6, 0.6)

    assert "evi_grade" not in body["stats"]
    assert body["report_html"].count('class="grade-box') == 1
