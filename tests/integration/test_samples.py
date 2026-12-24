import json
import re
import zipfile
from io import BytesIO

import pytest

from terrascope.app import create_app
from terrascope.core.sentinel_client import SentinelClient
from terrascope.samples import SAMPLE_REQUESTS, recording_path


@pytest.fixture
def client(monkeypatch):
    def fail(*args):
        raise AssertionError("an example must not contact Sentinel Hub")

    monkeypatch.setattr(SentinelClient, "from_env", fail)
    monkeypatch.setattr(SentinelClient, "for_credentials", fail)
    return create_app(env="testing").test_client()


def test_every_analysis_has_an_example(client):
    rules = {rule.rule for rule in client.application.url_map.iter_rules()}
    analyses = {rule.split("/")[1] for rule in rules if rule.endswith("/sample")}

    assert analyses == set(SAMPLE_REQUESTS)
    assert all(recording_path(name).is_file() for name in analyses)


@pytest.mark.parametrize("name", SAMPLE_REQUESTS)
def test_example_runs_without_credentials(client, name):
    response = client.post(f"/{name}/sample", json={})

    body = response.get_json()
    assert response.status_code == 200
    assert body["layers"]
    assert body["request"] == SAMPLE_REQUESTS[name]
    assert "NaN" not in json.dumps(body["stats"])


@pytest.mark.parametrize("name", SAMPLE_REQUESTS)
def test_example_can_be_downloaded(client, name):
    pdf = client.post(f"/{name}/sample/pdf", json={})
    maps = client.post(f"/{name}/sample/geotiff", json={})

    assert pdf.data.startswith(b"%PDF")
    assert pdf.headers["Content-Disposition"] == f"attachment; filename=terrascope_{name}.pdf"
    layers = client.post(f"/{name}/sample", json={}).get_json()["layers"]
    with zipfile.ZipFile(BytesIO(maps.data)) as archive:
        assert len(archive.namelist()) == len(layers) + 1


@pytest.mark.parametrize("name", SAMPLE_REQUESTS)
def test_page_has_a_field_for_every_example_parameter(client, name):
    html = client.get(f"/{name}").get_data(as_text=True)
    ids = set(re.findall(r'\bid="([^"]+)"', html))

    assert "sample-button" in html
    assert set(SAMPLE_REQUESTS[name]) - {"geometry"} <= ids


def test_examples_stay_small():
    assert sum(recording_path(name).stat().st_size for name in SAMPLE_REQUESTS) < 1_000_000
