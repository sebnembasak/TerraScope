import numpy as np
import pytest

from core.area import AreaOfInterest
from services import disease_risk_service, moisture_analysis_service, ndre_analysis_service
from services.coverage import is_mostly_clear, require_mostly_clear
from utils.errors import NoDataError

NAN = float("nan")
BBOX = (32.90, 37.60, 32.92, 37.62)
TRIANGLE = {
    "type": "Polygon",
    "coordinates": [[[32.90, 37.60], [32.92, 37.60], [32.91, 37.62], [32.90, 37.60]]],
}
PAYLOAD = {"bbox": list(BBOX), "start_date": "2025-04-01", "end_date": "2025-06-30"}
MODULES = {
    "/ndre_analysis": ndre_analysis_service,
    "/moisture_analysis": moisture_analysis_service,
    "/disease_risk": disease_risk_service,
}


def _raster(clear_rows, value=0.5):
    raster = np.full((10, 10), NAN)
    raster[:clear_rows] = value
    return raster


def test_half_of_the_raster_must_be_clear():
    assert is_mostly_clear(_raster(5))
    assert not is_mostly_clear(_raster(4))
    assert not is_mostly_clear(np.empty((0, 0)))


def test_pixels_outside_the_polygon_do_not_count_as_clouds():
    raster = _raster(4)

    require_mostly_clear(raster, AreaOfInterest.from_geojson(TRIANGLE))
    with pytest.raises(NoDataError):
        require_mostly_clear(raster, BBOX)


@pytest.mark.parametrize("url", MODULES)
@pytest.mark.parametrize("clear_rows", [0, 4])
def test_cloudy_area_gets_no_advice(client, monkeypatch, url, clear_rows):
    monkeypatch.setattr(MODULES[url], "fetch_index", lambda *_: _raster(clear_rows))

    response = client.post(url, json=PAYLOAD)

    assert response.status_code == NoDataError.status_code
    assert "bulutsuz" in response.get_json()["error"]


@pytest.mark.parametrize("url", ["/ndre_analysis", "/moisture_analysis"])
def test_mostly_clear_area_is_analysed(client, monkeypatch, url):
    monkeypatch.setattr(MODULES[url], "fetch_index", lambda *_: _raster(6))

    response = client.post(url, json=PAYLOAD)

    assert response.status_code == 200
    assert "NaN" not in response.get_data(as_text=True)


def test_clear_area_without_vegetation_is_not_blamed_on_clouds(client, monkeypatch):
    monkeypatch.setattr(disease_risk_service, "fetch_index", lambda *_: _raster(10, value=0.1))

    response = client.post("/disease_risk", json=PAYLOAD)

    assert response.status_code == NoDataError.status_code
    assert "vejetasyon" in response.get_json()["error"]
