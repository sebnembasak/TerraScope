from __future__ import annotations

from datetime import date
from typing import Any

import numpy as np
import pytest
from flask import Flask
from flask.testing import FlaskClient
from sentinelhub.exceptions import DownloadFailedException

from terrascope.app import create_app
from terrascope.core.sentinel_client import SentinelClient
from terrascope.services.ndvi_anomaly_service import NdviAnomalyService
from terrascope.services.plant_stress_service import PlantStressService
from terrascope.services.results import CommentedResult
from terrascope.utils.errors import ConfigurationError, NoDataError

VALID_BBOX = [32.40, 37.80, 32.50, 37.90]
VALID_RANGE = {"bbox": VALID_BBOX, "start_date": "2025-06-01", "end_date": "2025-06-30"}

PAGES = [
    "/",
    "/education",
    "/api-key",
    "/agricultural_analysis",
    "/plant_stress",
    "/fire_analysis",
    "/green_city_analysis",
    "/moisture_analysis",
    "/ndre_analysis",
    "/ndvi_anomaly",
    "/parcel_analysis",
    "/peak_ndvi_analysis",
]


@pytest.mark.parametrize("path", PAGES)
def test_pages_render(client: FlaskClient, path: str) -> None:
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("name", ["teknik-rapor.pdf", "technical-report.pdf"])
def test_report_is_linked_from_the_home_page(client: FlaskClient, name: str) -> None:
    url = f"/static/documents/{name}"

    assert f'href="{url}"' in client.get("/").get_data(as_text=True)
    assert client.get(url).mimetype == "application/pdf"


def test_api_key_page_collects_no_personal_data(client: FlaskClient) -> None:
    page = client.get("/api-key").get_data(as_text=True).partition("<dialog")[0]

    assert "<form" not in page
    assert 'href="https://insights.planet.com/sign-up/"' in page


def test_every_page_is_covered(app: Flask) -> None:
    pages = {rule.rule for rule in app.url_map.iter_rules() if "GET" in (rule.methods or ())}

    assert pages - {"/health", "/static/<path:filename>"} == set(PAGES)


def test_health(client: FlaskClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_removed_debug_endpoint_is_gone(client: FlaskClient) -> None:
    assert client.get("/test_connection").status_code == 404


def test_non_json_body_is_rejected(client: FlaskClient) -> None:
    response = client.post("/plant_stress", data="bbox=1,2,3,4")
    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_REQUEST"


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"bbox": "x", "start_date": "2025-06-01", "end_date": "2025-06-30"}, "bbox"),
        (
            {
                "bbox": [32.5, 37.8, 32.4, 37.9],
                **{k: VALID_RANGE[k] for k in ("start_date", "end_date")},
            },
            "bbox",
        ),
        ({"bbox": [20, 30, 40, 50], "start_date": "2025-06-01", "end_date": "2025-06-30"}, "bbox"),
        ({"bbox": VALID_BBOX, "start_date": "2025-13-01", "end_date": "2025-06-30"}, "start_date"),
        ({"bbox": VALID_BBOX, "start_date": "2025-06-01", "end_date": "2999-01-01"}, "end_date"),
        ({"bbox": VALID_BBOX, "end_date": "2025-06-30"}, "start_date"),
        ({**VALID_RANGE, "start_date": "2025-07-01"}, ""),
    ],
)
def test_invalid_payload_returns_field_details(
    client: FlaskClient, payload: dict[str, Any], field: str
) -> None:
    response = client.post("/plant_stress", json=payload)
    body = response.get_json()

    assert response.status_code == 400
    assert body["code"] == "INVALID_REQUEST"
    assert field in {detail["field"] for detail in body["details"]}
    assert "traceback" not in body


def test_bbox_accepts_comma_separated_string(
    client: FlaskClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, Any] = {}

    def fake_analysis(_: Any, area: Any, start: date, end: date) -> CommentedResult[Any]:
        captured.update(bbox=tuple(area), start=start, end=end)
        return CommentedResult(stats={}, charts={}, commentary="")

    monkeypatch.setattr(PlantStressService, "analyze", fake_analysis)
    response = client.post("/plant_stress", json={**VALID_RANGE, "bbox": "32.4,37.8,32.5,37.9"})

    assert response.status_code == 200
    assert captured == {
        "bbox": (32.4, 37.8, 32.5, 37.9),
        "start": date(2025, 6, 1),
        "end": date(2025, 6, 30),
    }


def test_unexpected_error_hides_internals(
    client: FlaskClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(*_: Any) -> None:
        raise RuntimeError("internal secret detail")

    monkeypatch.setattr(PlantStressService, "analyze", explode)
    response = client.post("/plant_stress", json=VALID_RANGE)

    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_ERROR"
    assert "internal secret detail" not in response.get_data(as_text=True)


def test_no_data_maps_to_422(client: FlaskClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def no_data(*_: Any) -> None:
        raise NoDataError()

    monkeypatch.setattr(PlantStressService, "analyze", no_data)
    response = client.post("/plant_stress", json=VALID_RANGE)

    assert response.status_code == 422
    assert response.get_json()["code"] == "NO_DATA"


def test_sentinel_hub_failure_maps_to_502(
    client: FlaskClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def upstream_down(*_: Any) -> None:
        raise DownloadFailedException("token expired")

    monkeypatch.setattr(PlantStressService, "analyze", upstream_down)
    response = client.post("/plant_stress", json=VALID_RANGE)

    assert response.status_code == 502
    assert response.get_json()["code"] == "UPSTREAM_ERROR"


def test_ndvi_anomaly_defaults_to_threshold_method(
    client: FlaskClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, Any] = {}

    def fake_analysis(*args: Any, **kwargs: Any) -> CommentedResult[Any]:
        captured.update(kwargs)
        return CommentedResult(stats={}, charts={}, commentary="")

    monkeypatch.setattr(NdviAnomalyService, "analyze", fake_analysis)
    response = client.post(
        "/ndvi_anomaly",
        json={
            "bbox": VALID_BBOX,
            "start_date_1": "2025-05-01",
            "end_date_1": "2025-05-15",
            "start_date_2": "2025-06-01",
            "end_date_2": "2025-06-15",
        },
    )

    assert response.status_code == 200
    assert captured == {"method": "threshold", "contamination": 0.02}


def test_method_not_allowed_is_json_for_api_calls(client: FlaskClient) -> None:
    response = client.post("/education", json={})
    assert response.status_code == 405
    assert response.get_json()["code"] == "HTTP_405"


SQUARE = {
    "type": "Polygon",
    "coordinates": [[[32.4, 37.8], [32.5, 37.8], [32.5, 37.9], [32.4, 37.9], [32.4, 37.8]]],
}


def test_geometry_replaces_bbox_and_reaches_the_service(
    client: FlaskClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, Any] = {}

    def fake_analysis(_: Any, area: Any, start: date, end: date) -> CommentedResult[Any]:
        captured["area"] = area
        return CommentedResult(stats={}, charts={}, commentary="")

    monkeypatch.setattr(PlantStressService, "analyze", fake_analysis)
    response = client.post(
        "/plant_stress",
        json={**VALID_RANGE, "bbox": "0,0,1,1", "geometry": SQUARE},
    )

    assert response.status_code == 200
    area = captured["area"]
    assert area.bbox == pytest.approx((32.4, 37.8, 32.5, 37.9))
    assert area.polygon is not None


@pytest.mark.parametrize(
    "geometry",
    [
        {"type": "Point", "coordinates": [32.4, 37.8]},
        {
            "type": "Polygon",
            "coordinates": [[[32.4, 37.8], [32.5, 37.9], [32.5, 37.8], [32.4, 37.9], [32.4, 37.8]]],
        },
        {"type": "Polygon"},
    ],
)
def test_invalid_geometry_is_rejected(client: FlaskClient, geometry: dict[str, Any]) -> None:
    response = client.post("/plant_stress", json={**VALID_RANGE, "geometry": geometry})

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_REQUEST"


def test_missing_credentials_only_affect_analyses(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(_budget: Any) -> None:
        raise ConfigurationError("Sentinel Hub kimlik bilgileri eksik.")

    monkeypatch.setattr(SentinelClient, "from_env", missing)
    client = create_app(env="testing").test_client()

    assert client.get("/health").status_code == 200
    assert client.get("/ndre_analysis").status_code == 200
    assert client.post("/ndre_analysis", json=VALID_RANGE).status_code == 500


def test_requests_share_one_client_per_application(
    imagery: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    imagery.image = np.zeros((4, 4, 3), dtype=np.uint8)
    built = []

    def build(_budget: Any) -> Any:
        built.append(imagery)
        return imagery

    monkeypatch.setattr(SentinelClient, "from_env", build)
    client = create_app(env="testing").test_client()
    for _ in range(3):
        response = client.post("/get_satellite_image", json={**VALID_RANGE, "mode": "true_color"})
        assert response.status_code == 200

    assert len(built) == 1


def test_maps_are_returned_as_layers_with_a_legend(client: FlaskClient, imagery: Any) -> None:
    imagery.index = lambda _: np.full((10, 10), 0.5, dtype=np.float32)

    body = client.post("/ndre_analysis", json=VALID_RANGE).get_json()

    (layer,) = body["layers"]
    assert layer["title"] == "NDRE Haritası (Klorofil Göstergesi)"
    assert layer["image"] != body["charts"]["ndre_heatmap"]
    assert layer["legend"]["labels"] == ["0", "0.7"]


def test_reports_return_the_same_maps_as_layers(client: FlaskClient, imagery: Any) -> None:
    imagery.index = lambda _: np.full((10, 10), 0.5, dtype=np.float32)
    imagery.image = np.zeros((10, 10, 3), dtype=np.uint8)

    body = client.post(
        "/fire_analysis", json={"bbox": VALID_BBOX, "fire_date": "2024-07-15"}
    ).get_json()

    assert [layer["legend"] is None for layer in body["layers"]] == [False, False, True]
    assert not any(layer["image"] in body["report_html"] for layer in body["layers"])


@pytest.mark.parametrize("kind", ["pdf", "geotiff"])
def test_downloads_validate_the_request(client, kind):
    response = client.post(f"/ndre_analysis/{kind}", json={})

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_REQUEST"


def test_unknown_download_format_is_not_found(client):
    assert client.post("/ndre_analysis/docx", json={}).status_code == 404
