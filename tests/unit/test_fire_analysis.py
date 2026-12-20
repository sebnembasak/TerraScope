from datetime import date

import numpy as np
import pytest

from analyses.burn_severity import SEVERITY_CLASSES, classify, summarize
from services import fire_analysis_service
from services.fire_analysis_service import FireAnalysisService, fire_windows
from utils.errors import NoDataError

BBOX = [32.45, 37.85, 32.50, 37.89]


@pytest.mark.parametrize(
    ("value", "label"),
    [
        (-0.5, "Yüksek yeniden büyüme"),
        (-0.25, "Düşük yeniden büyüme"),
        (0.0, "Yanmamış"),
        (0.099, "Yanmamış"),
        (0.1, "Düşük şiddet"),
        (0.27, "Orta-düşük şiddet"),
        (0.44, "Orta-yüksek şiddet"),
        (0.66, "Yüksek şiddet"),
        (1.5, "Yüksek şiddet"),
    ],
)
def test_classify_follows_usgs_bounds(value, label):
    (index,) = classify([value])
    assert SEVERITY_CLASSES[int(index)].label == label


def test_classify_keeps_nan():
    assert np.isnan(classify([np.nan])[0])


def test_unburned_scene_has_no_burned_share():
    rng = np.random.default_rng(0)
    summary = summarize(rng.normal(0.0, 0.03, size=(50, 50)))

    assert summary.burned_fraction == pytest.approx(0.0, abs=0.01)


def test_summary_is_relative_to_clear_pixels():
    dnbr = np.array([[0.5, 0.5], [0.0, np.nan]])

    summary = summarize(dnbr)

    assert summary.valid_fraction == pytest.approx(0.75)
    assert summary.burned_fraction == pytest.approx(2 / 3)
    assert sum(summary.class_fractions) == pytest.approx(1.0)


def test_fire_windows_bracket_the_fire_date():
    pre, post = fire_windows(date(2021, 7, 28))

    assert pre == (date(2021, 4, 29), date(2021, 7, 27))
    assert post == (date(2021, 7, 28), date(2021, 8, 11))


def _patch_fetch(monkeypatch, pre, post):
    monkeypatch.setattr(
        FireAnalysisService, "fetch_indices", lambda self, bbox, queries: [pre, post]
    )
    monkeypatch.setattr(fire_analysis_service, "fetch_data", lambda *args: np.zeros((4, 4, 3)))


def test_report_counts_only_real_burns(monkeypatch):
    pre = np.full((4, 4), 0.5)
    post = pre.copy()
    post[:2] = -0.2
    _patch_fetch(monkeypatch, pre, post)

    html = FireAnalysisService().analyze(BBOX, "2025-06-01")

    assert "(%50.00)" in html
    assert "Yüksek şiddet" in html


def test_fully_clouded_windows_raise_no_data(monkeypatch):
    _patch_fetch(monkeypatch, np.full((4, 4), np.nan), np.full((4, 4), 0.2))

    with pytest.raises(NoDataError):
        FireAnalysisService().analyze(BBOX, "2025-06-01")
