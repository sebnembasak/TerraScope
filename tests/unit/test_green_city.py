import numpy as np
import pytest

from services import green_city_service

PAYLOAD = {
    "bbox": [32.45, 37.85, 32.50, 37.89],
    "start_date": "2025-06-01",
    "end_date": "2025-06-30",
}


@pytest.mark.parametrize("mode", sorted(green_city_service._MODES))
def test_endpoint_returns_rendered_report_and_stats(monkeypatch, client, mode):
    requested = []

    def fake_fetch(area, start_date, end_date, evalscript_mode):
        requested.append(evalscript_mode)
        return np.zeros((4, 4, 3))

    monkeypatch.setattr(green_city_service, "fetch_data", fake_fetch)

    response = client.post("/green_city_analysis", json={**PAYLOAD, "mode": mode})
    body = response.get_json()

    assert response.status_code == 200
    assert requested == [mode]
    assert body["stats"]["mode"] == mode
    assert body["stats"]["area_km2"] == pytest.approx(19.5, rel=0.01)
    assert body["stats"]["title"] in body["report_html"]
    assert "data:image/png;base64," in body["report_html"]
