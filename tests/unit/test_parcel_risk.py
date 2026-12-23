import numpy as np
import pytest

from core.sentinel_client import SentinelClient
from services.config_data import CROP_CALENDAR_TR, REGION_LABELS, STAGE_LABELS
from services.parcel_risk_service import _risk_level

BBOX = [32.45, 37.85, 32.50, 37.89]


@pytest.fixture
def cube(monkeypatch):
    data = {
        name: np.full((4, 4), value)
        for name, value in {"ndvi": 0.3, "ndre": 0.2, "ndmi": 0.05}.items()
    }
    monkeypatch.setattr("core.sentinel_client.get_sentinel_hub_config", lambda: None)
    monkeypatch.setattr(SentinelClient, "fetch_cube", lambda self, bbox, day: data)
    return data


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
        ("aycicegi", "2025-05-10", "tanımlı risk kuralı yok"),
        ("pamuk", "2025-06-15", "tanımlı risk kuralı yok"),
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


def test_missing_cube_returns_no_data(client, cube, monkeypatch):
    monkeypatch.setattr(SentinelClient, "fetch_cube", lambda self, bbox, day: None)

    assert _post(client, "bugday").status_code == 422
