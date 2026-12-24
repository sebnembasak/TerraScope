from datetime import date
from typing import get_args

import numpy as np
import pytest

from terrascope.config.crops import CROP_CALENDAR_TR, REGION_LABELS, STAGE_LABELS
from terrascope.routes.schemas import ParcelRiskRequest
from terrascope.services.crop_analytics import CROP_RULES, assess_crop
from terrascope.services.parcel_risk_service import _risk_level
from terrascope.utils.errors import InvalidRequestError

BBOX = [32.45, 37.85, 32.50, 37.89]


@pytest.fixture
def cube(imagery):
    imagery.cube = {
        name: np.full((4, 4), value)
        for name, value in {"ndvi": 0.3, "ndre": 0.2, "ndmi": 0.05}.items()
    }
    return imagery.cube


def _post(client, crop_type, end_date="2025-05-10"):
    return client.post(
        "/parcel_risk", json={"bbox": BBOX, "crop_type": crop_type, "end_date": end_date}
    )


@pytest.mark.parametrize(
    ("score", "level"),
    [(None, None), (0, "low"), (40, "low"), (41, "medium"), (75, "medium"), (76, "high")],
)
def test_risk_level_bounds(score, level):
    assert _risk_level(score) == level


def test_stressed_wheat_at_flowering_is_high_risk(client, cube):
    body = _post(client, "bugday").get_json()

    assert body["stats"]["risk_level"] == "high"
    assert body["stats"]["stage"] == "flowering"
    assert body["stats"]["analysis_date"] == "2025-05-10"
    assert body["stats"]["index_means"] == {"ndvi_mean": pytest.approx(0.3)}
    assert "90/100" in body["report_html"]
    assert body["stats"]["findings"][0] in body["report_html"]


@pytest.mark.parametrize("crop_type", ["bugday", "aycicegi", "pamuk", "misir"])
def test_every_crop_shows_two_maps(client, cube, crop_type):
    response = _post(client, crop_type)

    assert response.status_code == 200
    assert response.get_json()["report_html"].count("data:image/png;base64,") == 2


@pytest.mark.parametrize(
    ("crop_type", "end_date", "reason"),
    [
        ("aycicegi", "2025-05-10", "toprağı henüz tam örtmez"),
        ("pamuk", "2025-06-15", "toprağı henüz tam örtmez"),
        ("aycicegi", "2025-08-10", "doğal olarak kurur"),
        ("pamuk", "2025-10-01", "yaprak döktürücü"),
        ("bugday", "2025-06-15", "doğal olarak kurur"),
        ("misir", "2025-09-01", "doğal olarak kurur"),
        ("bugday", "2025-01-15", "gelişim dönemlerinin dışında"),
        ("misir", "2025-01-15", "gelişim dönemlerinin dışında"),
    ],
)
def test_stage_without_rule_has_no_score(client, cube, crop_type, end_date, reason):
    body = _post(client, crop_type, end_date).get_json()

    assert body["stats"]["risk_score"] is None
    assert body["stats"]["risk_level"] is None
    assert "/100" not in body["report_html"]
    assert "Değerlendirilmedi" in body["report_html"]
    assert reason in body["report_html"]


def test_calendar_codes_have_labels():
    for calendar in CROP_CALENDAR_TR.values():
        assert calendar["region_default"] in REGION_LABELS
        assert set(calendar["phenology"]) <= set(STAGE_LABELS)


def test_index_without_data_is_shown_as_missing(client, cube):
    cube["ndre"] = np.full((4, 4), np.nan)

    html = _post(client, "pamuk").get_json()["report_html"]

    assert html.count("data:image/png;base64,") == 1
    assert "Görüntü Yok" in html


def test_missing_cube_returns_no_data(client, imagery):
    imagery.cube = None

    assert _post(client, "bugday").status_code == 422


@pytest.mark.parametrize(("clear_rows", "status"), [(1, 422), (2, 200)])
def test_mostly_cloudy_parcel_gets_no_score(client, cube, clear_rows, status):
    for raster in cube.values():
        raster[clear_rows:] = np.nan

    response = _post(client, "bugday")

    assert response.status_code == status
    assert ("Başka bir tarih deneyin" in response.get_json().get("error", "")) is (status == 422)


def test_index_without_data_is_not_scored_as_stress(client, cube):
    cube["ndre"] = np.full((4, 4), np.nan)

    stats = _post(client, "pamuk", "2025-08-01").get_json()["stats"]

    assert stats["risk_score"] is None
    assert "NDRE verisi yok" in stats["findings"][0]
    assert stats["index_means"] == {}


def test_every_crop_has_a_calendar_rules_and_a_request_option():
    requested = get_args(ParcelRiskRequest.model_fields["crop_type"].annotation)

    assert set(requested) == set(CROP_RULES) == set(CROP_CALENDAR_TR)
    for crop_type, crop in CROP_RULES.items():
        stages = set(CROP_CALENDAR_TR[crop_type]["phenology"])
        assert set(crop.rules) | set(crop.unscored) == stages
        assert not set(crop.rules) & set(crop.unscored)


def test_unknown_crop_is_not_treated_as_wheat():
    with pytest.raises(InvalidRequestError, match="arpa"):
        assess_crop("arpa", {}, date(2025, 5, 10))
