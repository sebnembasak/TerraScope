import numpy as np
import pytest

from terrascope.services.plant_stress_service import relative_levels

PAYLOAD = {
    "bbox": [32.90, 37.60, 32.92, 37.62],
    "start_date": "2025-06-01",
    "end_date": "2025-06-30",
}


@pytest.fixture
def field(imagery):
    """Uniform healthy field of ten rows."""
    rasters = {
        "ndvi": np.full((10, 10), 0.8),
        "ndre": np.full((10, 10), 0.5),
        "msi": np.full((10, 10), 0.5),
    }
    imagery.index = lambda query: rasters[query.index]
    return rasters


def _stats(client):
    response = client.post("/plant_stress", json=PAYLOAD)
    assert response.status_code == 200
    return response.get_json()["stats"]


def test_uniform_field_has_no_lagging_places(client, field):
    assert _stats(client)["below_reference_percent"] == 0


def test_chlorophyll_and_water_are_told_apart(client, field):
    field["ndre"][0] = 0.3
    field["msi"][1:3] = 1.0
    field["ndre"][3], field["msi"][3] = 0.3, 1.0

    stats = _stats(client)

    assert stats["low_chlorophyll_percent"] == 20
    assert stats["low_water_percent"] == 30
    assert stats["low_both_percent"] == 10
    assert stats["below_reference_percent"] == 40


def test_sparse_cover_is_reported_but_not_called_stressed(client, field):
    field["ndvi"][:4], field["ndre"][:4] = 0.3, 0.1
    field["ndvi"][9] = 0.05

    stats = _stats(client)

    assert stats["below_reference_percent"] == 0
    assert stats["sparse_percent"] == pytest.approx(40 / 90 * 100, abs=0.01)
    assert stats["assessed_pixels"] == 50


def test_field_without_developed_canopy_is_not_assessed(client, field):
    field["ndvi"][:] = 0.3

    response = client.post("/plant_stress", json=PAYLOAD)

    assert response.status_code == 422
    assert "seyrek" in response.get_json()["error"]


def test_levels_are_relative_to_the_best_plants():
    chlorophyll, water = relative_levels(
        np.array([0.5] * 9 + [0.25, np.nan]), np.array([0.5] * 9 + [1.0, np.nan])
    )

    assert chlorophyll[:10].tolist() == [100] * 9 + [50]
    assert water[:10].tolist() == [100] * 9 + [50]
    assert np.isnan(chlorophyll[10])


def test_marked_area_is_also_given_for_other_limits(client, field):
    field["ndre"][0], field["ndre"][1], field["ndre"][2] = 0.3, 0.375, 0.425

    stats = _stats(client)

    assert stats["below_reference_percent"] == 20
    assert stats["below_alternative_percents"] == {"70": 10, "90": 30}
