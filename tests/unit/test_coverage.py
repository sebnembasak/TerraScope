import numpy as np
import pytest

from core.area import AreaOfInterest
from services import (
    disease_risk_service,
    moisture_analysis_service,
    ndre_analysis_service,
    ndvi_anomaly_service,
)
from services.coverage import is_mostly_clear, require_mostly_clear
from services.yield_forecast_service import YieldForecastService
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


def _stub_indices(monkeypatch, module, raster, **by_index):
    monkeypatch.setattr(
        module, "fetch_indices", lambda _, queries: [by_index.get(q.index, raster) for q in queries]
    )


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
    _stub_indices(monkeypatch, MODULES[url], _raster(clear_rows))

    response = client.post(url, json=PAYLOAD)

    assert response.status_code == NoDataError.status_code
    assert "bulutsuz" in response.get_json()["error"]


@pytest.mark.parametrize("url", ["/ndre_analysis", "/moisture_analysis"])
def test_mostly_clear_area_is_analysed(client, monkeypatch, url):
    _stub_indices(monkeypatch, MODULES[url], _raster(6))

    response = client.post(url, json=PAYLOAD)

    assert response.status_code == 200
    assert "NaN" not in response.get_data(as_text=True)
    assert response.get_json().keys() == {"stats", "charts", "commentary"}


@pytest.mark.parametrize("url", MODULES)
def test_clear_area_without_vegetation_is_not_blamed_on_clouds(client, monkeypatch, url):
    _stub_indices(monkeypatch, MODULES[url], _raster(10, value=0.1))

    response = client.post(url, json=PAYLOAD)

    assert response.status_code == NoDataError.status_code
    assert "vejetasyon" in response.get_json()["error"]


def test_bare_soil_does_not_lower_the_ndre_mean(client, monkeypatch):
    ndvi, ndre = _raster(10, value=0.6), _raster(10, value=0.5)
    ndvi[:4], ndre[:4] = 0.1, 0.0
    _stub_indices(monkeypatch, ndre_analysis_service, None, ndvi=ndvi, ndre=ndre)

    stats = client.post("/ndre_analysis", json=PAYLOAD).get_json()["stats"]

    assert stats["mean_ndre"] == 0.5
    assert stats["vegetated_percent"] == 60.0


@pytest.mark.parametrize("contamination", [0.05, 0.3])
def test_moisture_shares_describe_the_field_not_the_sensitivity(client, monkeypatch, contamination):
    ndmi = _raster(10, value=0.4)
    ndmi[:3], ndmi[3] = 0.1, 0.7
    _stub_indices(monkeypatch, moisture_analysis_service, _raster(10), ndmi=ndmi)

    response = client.post("/moisture_analysis", json={**PAYLOAD, "contamination": contamination})
    stats = response.get_json()["stats"]

    assert stats["dry_area_percent"] == 30.0
    assert stats["wet_area_percent"] == 10.0


def test_ndvi_change_needs_both_periods_clear(monkeypatch):
    periods = iter([_raster(10), _raster(4)])
    monkeypatch.setattr(ndvi_anomaly_service, "fetch_index", lambda *_: next(periods))

    with pytest.raises(NoDataError, match="bulutsuz"):
        ndvi_anomaly_service.ndvi_anomaly_analysis(
            BBOX, "2025-05-01", "2025-05-15", "2025-07-01", "2025-07-15"
        )


@pytest.mark.parametrize(
    ("current", "message"), [(_raster(4), "bulutsuz"), (_raster(10, value=0.01), "bitki örtüsü")]
)
def test_yield_gap_is_not_perfect_without_data(monkeypatch, current, message):
    monkeypatch.setattr(
        YieldForecastService, "fetch_indices", lambda *_: [current, _raster(10, value=0.8)]
    )

    with pytest.raises(NoDataError, match=message):
        YieldForecastService().analyze_yield_gap(BBOX, "2025-06-15", "2024-04-01", "2024-09-30")
