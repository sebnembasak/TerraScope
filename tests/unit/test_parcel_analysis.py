from datetime import date
from typing import get_args

import numpy as np
import pytest

from terrascope.config.crops import CROP_CALENDAR_TR, REGION_LABELS, STAGE_LABELS
from terrascope.routes.schemas import ParcelAnalysisRequest
from terrascope.services.crop_analytics import CROP_GUIDES, observe_crop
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
        "/parcel_analysis", json={"bbox": BBOX, "crop_type": crop_type, "end_date": end_date}
    )


def test_report_shows_measured_values_without_a_score(client, cube):
    body = _post(client, "bugday").get_json()

    assert body["stats"]["stage"] == "flowering"
    assert body["stats"]["analysis_date"] == "2025-05-10"
    assert body["stats"]["index_means"] == {
        "ndvi_mean": pytest.approx(0.3),
        "ndre_mean": pytest.approx(0.2),
        "ndmi_mean": pytest.approx(0.05),
    }
    assert not {"risk_score", "risk_level", "diagnosis"} & set(body["stats"])
    assert "/100" not in body["report_html"]
    assert "0.30" in body["report_html"]
    assert "risk puanı veya teşhis değildir" in body["report_html"]


@pytest.mark.parametrize("crop_type", ["bugday", "aycicegi", "pamuk", "misir"])
def test_every_crop_shows_two_maps(client, cube, crop_type):
    response = _post(client, crop_type)

    assert response.status_code == 200
    assert response.get_json()["report_html"].count("data:image/png;base64,") == 2


@pytest.mark.parametrize(
    ("crop_type", "end_date", "note"),
    [
        ("aycicegi", "2025-05-10", "toprağı henüz tam örtmez"),
        ("pamuk", "2025-06-15", "toprağı henüz tam örtmez"),
        ("aycicegi", "2025-08-10", "doğal olarak kurur"),
        ("pamuk", "2025-10-01", "yaprak döktürücü"),
        ("aycicegi", "2025-07-01", "susuzluğa duyarlıdır"),
        ("pamuk", "2025-08-01", "yaprak veya toprak analizi"),
        ("bugday", "2025-06-15", "doğal olarak kurur"),
        ("misir", "2025-09-01", "doğal olarak kurur"),
        ("bugday", "2025-01-15", "gelişim dönemlerinin dışında"),
        ("misir", "2025-01-15", "gelişim dönemlerinin dışında"),
    ],
)
def test_report_explains_the_growth_stage(client, cube, crop_type, end_date, note):
    assert note in _post(client, crop_type, end_date).get_json()["report_html"]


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
def test_mostly_cloudy_parcel_gets_no_report(client, cube, clear_rows, status):
    for raster in cube.values():
        raster[clear_rows:] = np.nan

    response = _post(client, "bugday")

    assert response.status_code == status
    assert ("Başka bir tarih deneyin" in response.get_json().get("error", "")) is (status == 422)


def test_index_without_data_has_no_mean(client, cube):
    cube["ndre"] = np.full((4, 4), np.nan)

    body = _post(client, "pamuk", "2025-08-01").get_json()

    assert body["stats"]["index_means"]["ndre_mean"] is None
    assert "veri yok" in body["report_html"]


def test_every_crop_has_a_calendar_notes_and_a_request_option():
    requested = get_args(ParcelAnalysisRequest.model_fields["crop_type"].annotation)

    assert set(requested) == set(CROP_GUIDES) == set(CROP_CALENDAR_TR)
    for crop_type, guide in CROP_GUIDES.items():
        assert set(guide.stage_notes) == set(CROP_CALENDAR_TR[crop_type]["phenology"])


def test_unknown_crop_is_not_treated_as_wheat():
    with pytest.raises(InvalidRequestError, match="arpa"):
        observe_crop("arpa", {}, date(2025, 5, 10))


def _post_years(client, years, end_date="2025-05-10"):
    return client.post(
        "/parcel_analysis",
        json={
            "bbox": BBOX,
            "crop_type": "bugday",
            "end_date": end_date,
            "same_crop_years": years,
        },
    )


def test_selected_years_are_measured_on_the_same_day(client, cube, imagery):
    imagery.cubes_by_year[2021] = {name: np.full((4, 4), 0.61) for name in cube}
    imagery.cubes_by_year[2023] = None

    body = _post_years(client, [2023, 2021]).get_json()

    assert imagery.cube_targets == [date(2025, 5, 10), date(2021, 5, 10), date(2023, 5, 10)]
    first, second = body["stats"]["same_crop_years"]
    assert first == {"year": 2021, **dict.fromkeys(("ndvi", "ndre", "ndmi"), pytest.approx(0.61))}
    assert second == {"year": 2023, "ndvi": None, "ndre": None, "ndmi": None}
    assert "<td>2021</td><td>0.61</td>" in body["report_html"]
    assert "<td>2023</td><td>veri yok</td>" in body["report_html"]


def test_mostly_cloudy_year_has_no_values(client, cube, imagery):
    cloudy = {name: raster.copy() for name, raster in cube.items()}
    for raster in cloudy.values():
        raster[1:] = np.nan
    imagery.cubes_by_year[2021] = cloudy

    (past,) = _post_years(client, [2021]).get_json()["stats"]["same_crop_years"]

    assert past["ndvi"] is None


def test_no_year_is_compared_unless_selected(client, cube, imagery):
    body = _post(client, "bugday").get_json()

    assert imagery.cube_targets == [date(2025, 5, 10)]
    assert body["stats"]["same_crop_years"] == []
    assert "Karşılaştırma yapılmadı" in body["report_html"]


def test_leap_day_is_compared_with_february_28(client, cube, imagery):
    assert _post_years(client, [2020, 2023], "2024-02-29").status_code == 200
    assert imagery.cube_targets[1:] == [date(2020, 2, 29), date(2023, 2, 28)]


@pytest.mark.parametrize("years", [[2016], [2025], [2026], [2021, 2021], ["x"]])
def test_invalid_comparison_years_are_rejected(client, cube, years):
    assert _post_years(client, years).status_code == 400
