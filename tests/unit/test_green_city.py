import numpy as np
import pytest

from terrascope.services import green_city_service

PAYLOAD = {
    "bbox": [32.45, 37.85, 32.50, 37.89],
    "start_date": "2025-06-01",
    "end_date": "2025-06-30",
}


@pytest.mark.parametrize("mode", sorted(green_city_service._VISUALISATIONS))
def test_endpoint_returns_rendered_report_and_stats(imagery, client, mode):
    imagery.image = np.zeros((4, 4, 3))

    response = client.post("/green_city_analysis", json={**PAYLOAD, "mode": mode})
    body = response.get_json()

    assert response.status_code == 200
    assert imagery.modes == [mode]
    assert body["stats"]["mode"] == mode
    assert body["stats"]["area_km2"] == pytest.approx(19.5, rel=0.01)
    assert body["stats"]["title"] in body["report_html"]
    assert "data:image/png;base64," in body["report_html"]
    assert body["stats"]["marked_percent"] is None


def _forest(imagery, client, earlier, later):
    years = {2024: earlier, 2025: later}
    queries = []

    def index(query):
        queries.append(query)
        return np.array(years[query.start.year], dtype=float)

    imagery.index = index
    response = client.post("/green_city_analysis", json={**PAYLOAD, "mode": "forest_cut"})
    return response, queries


def test_forest_loss_compares_the_same_season_of_the_previous_year(imagery, client):
    response, queries = _forest(imagery, client, [[0.8, 0.8]], [[0.8, 0.8]])

    assert response.status_code == 200
    assert [(q.start.isoformat(), q.end.isoformat(), q.index) for q in queries] == [
        ("2024-06-01", "2024-06-30", "max_ndvi"),
        ("2025-06-01", "2025-06-30", "max_ndvi"),
    ]


def test_only_large_drops_of_dense_vegetation_count_as_forest_loss(imagery, client):
    response, _ = _forest(imagery, client, [[0.9, 0.9, 0.6, 0.9]], [[0.3, 0.8, 0.1, 0.9]])

    assert response.get_json()["stats"]["marked_percent"] == 25


def test_forest_loss_needs_clear_imagery_in_both_years(imagery, client):
    response, _ = _forest(imagery, client, [[np.nan, np.nan, np.nan, 0.9]], [[0.9] * 4])

    assert response.status_code == 422
