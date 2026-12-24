from datetime import date

import numpy as np
import pytest

from terrascope.core.area import AreaOfInterest
from terrascope.services.coverage import is_mostly_clear, require_mostly_clear
from terrascope.services.ndvi_anomaly_service import NdviAnomalyService
from terrascope.services.yield_forecast_service import YieldForecastService
from terrascope.utils.errors import NoDataError

NAN = float("nan")
BBOX = (32.90, 37.60, 32.92, 37.62)
TRIANGLE = {
    "type": "Polygon",
    "coordinates": [[[32.90, 37.60], [32.92, 37.60], [32.91, 37.62], [32.90, 37.60]]],
}
PAYLOAD = {"bbox": list(BBOX), "start_date": "2025-04-01", "end_date": "2025-06-30"}
URLS = ["/ndre_analysis", "/moisture_analysis", "/plant_stress"]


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


@pytest.mark.parametrize("url", URLS)
@pytest.mark.parametrize("clear_rows", [0, 4])
def test_cloudy_area_gets_no_advice(client, imagery, url, clear_rows):
    imagery.index = lambda _: _raster(clear_rows)

    response = client.post(url, json=PAYLOAD)

    assert response.status_code == NoDataError.status_code
    assert "bulutsuz" in response.get_json()["error"]


@pytest.mark.parametrize("url", ["/ndre_analysis", "/moisture_analysis"])
def test_mostly_clear_area_is_analysed(client, imagery, url):
    imagery.index = lambda _: _raster(6)

    response = client.post(url, json=PAYLOAD)

    assert response.status_code == 200
    assert "NaN" not in response.get_data(as_text=True)
    assert response.get_json().keys() == {"stats", "charts", "layers", "commentary"}


@pytest.mark.parametrize("url", URLS)
def test_clear_area_without_vegetation_is_not_blamed_on_clouds(client, imagery, url):
    imagery.index = lambda _: _raster(10, value=0.1)

    response = client.post(url, json=PAYLOAD)

    assert response.status_code == NoDataError.status_code
    assert "vejetasyon" in response.get_json()["error"]


def test_bare_soil_does_not_lower_the_ndre_mean(client, imagery):
    ndvi, ndre = _raster(10, value=0.6), _raster(10, value=0.5)
    ndvi[:4], ndre[:4] = 0.1, 0.0
    imagery.index = lambda query: {"ndvi": ndvi, "ndre": ndre}[query.index]

    stats = client.post("/ndre_analysis", json=PAYLOAD).get_json()["stats"]

    assert stats["mean_ndre"] == 0.5
    assert stats["vegetated_percent"] == 60.0


@pytest.mark.parametrize("contamination", [0.05, 0.3])
def test_moisture_statistics_do_not_depend_on_the_sensitivity(client, imagery, contamination):
    ndmi = _raster(10, value=0.4)
    ndmi[:3], ndmi[3] = 0.1, 0.7
    imagery.index = lambda query: {"ndvi": _raster(10), "ndmi": ndmi}[query.index]

    response = client.post("/moisture_analysis", json={**PAYLOAD, "contamination": contamination})
    stats = response.get_json()["stats"]

    assert stats == {
        "mean_ndmi": 0.34,
        "std_ndmi": 0.18,
        "vegetated_percent": 100.0,
    }


def test_ndvi_change_needs_both_periods_clear(imagery):
    periods = iter([_raster(10), _raster(4)])
    imagery.index = lambda _: next(periods)

    with pytest.raises(NoDataError, match="bulutsuz"):
        NdviAnomalyService(imagery).analyze(
            BBOX, date(2025, 5, 1), date(2025, 5, 15), date(2025, 7, 1), date(2025, 7, 15)
        )


@pytest.mark.parametrize(
    ("current", "message"), [(_raster(4), "bulutsuz"), (_raster(10, value=0.01), "bitki örtüsü")]
)
def test_yield_gap_is_not_perfect_without_data(imagery, current, message):
    best = _raster(10, value=0.8)
    imagery.index = lambda query: best if query.index == "max_ndvi" else current

    with pytest.raises(NoDataError, match=message):
        YieldForecastService(imagery).analyze(
            BBOX, date(2025, 6, 15), date(2024, 4, 1), date(2024, 9, 30)
        )
