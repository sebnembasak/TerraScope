import logging
from types import SimpleNamespace

import pytest
import requests
from oauthlib.oauth2 import InvalidClientError
from sentinelhub import SentinelHubDownloadClient
from sentinelhub.exceptions import DownloadFailedException

from terrascope.app import create_app
from terrascope.core import credentials, sentinel_client
from terrascope.core.credentials import PROVIDERS, get_sentinel_hub_config
from terrascope.core.unit_budget import UnitBudget

BODY = {
    "bbox": [32.40, 37.80, 32.41, 37.81],
    "start_date": "2024-06-01",
    "end_date": "2024-06-30",
}
SECRET = "very-secret-value"
HEADERS = {
    "X-Sentinel-Provider": "copernicus",
    "X-Sentinel-Client-Id": "visitor",
    "X-Sentinel-Client-Secret": SECRET,
}


@pytest.fixture(autouse=True)
def server_without_credentials(monkeypatch, tmp_path):
    for name in ("SH_CLIENT_ID", "SH_CLIENT_SECRET", "SH_PROVIDER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("TERRASCOPE_CACHE_MAX_MB", "0")
    monkeypatch.setattr(credentials, "ENV_FILE", tmp_path / ".env")
    get_sentinel_hub_config.cache_clear()
    yield
    get_sentinel_hub_config.cache_clear()


@pytest.fixture
def sessions(monkeypatch):
    """Configurations that a session was opened with."""
    opened = []

    def open_session(config):
        opened.append(config)
        return SimpleNamespace(config=config)

    monkeypatch.setattr(sentinel_client, "SentinelHubSession", open_session)
    return opened


@pytest.fixture
def downloads(monkeypatch, sessions):
    """Sessions and addresses that rasters were requested with."""
    calls = []

    class FakeDownloadClient:
        def __init__(self, session, config):
            self._session = session

        def download(self, requests, max_threads):
            calls.append((self._session.config, requests[0].url))
            raise DownloadFailedException("no imagery in tests")

    monkeypatch.setattr(sentinel_client, "SentinelHubDownloadClient", FakeDownloadClient)
    return calls


@pytest.fixture
def client():
    return create_app(env="testing").test_client()


def test_analysis_without_any_credentials_asks_for_them(client):
    response = client.post("/ndre_analysis", json=BODY)

    assert response.status_code == 401
    assert response.get_json()["code"] == "CREDENTIALS_REQUIRED"


@pytest.mark.parametrize("provider", list(PROVIDERS))
def test_analysis_runs_on_the_visitors_account(client, downloads, provider):
    client.post("/ndre_analysis", json=BODY, headers={**HEADERS, "X-Sentinel-Provider": provider})

    ((config, url),) = downloads
    assert (config.sh_client_id, config.sh_client_secret) == ("visitor", SECRET)
    assert config.sh_token_url == PROVIDERS[provider].token_url
    assert url.startswith(PROVIDERS[provider].base_url)


def test_visitors_credentials_are_not_kept(client, downloads):
    client.post("/ndre_analysis", json=BODY, headers=HEADERS)

    assert client.post("/ndre_analysis", json=BODY).status_code == 401
    assert "visitor" not in str(SentinelHubDownloadClient._CACHED_SESSIONS)
    assert len(downloads) == 1


def test_same_client_id_with_another_secret_opens_its_own_session(client, sessions, downloads):
    client.post("/ndre_analysis", json=BODY, headers=HEADERS)
    client.post("/ndre_analysis", json=BODY, headers={**HEADERS, "X-Sentinel-Client-Secret": "x"})

    assert [config.sh_client_secret for config in sessions] == [SECRET, "x"]


def test_visitors_do_not_use_the_servers_budget(monkeypatch, downloads):
    def refuse(self, units):
        raise AssertionError("the server's budget was used")

    monkeypatch.setattr(UnitBudget, "spend", refuse)
    client = create_app({"DAILY_UNITS": 1}, env="testing").test_client()

    client.post("/ndre_analysis", json=BODY, headers=HEADERS)

    assert len(downloads) == 1


@pytest.mark.parametrize(
    "change",
    [
        {"X-Sentinel-Client-Secret": ""},
        {"X-Sentinel-Client-Id": ""},
        {"X-Sentinel-Client-Id": "x" * 300},
        {"X-Sentinel-Provider": "https://evil.example"},
    ],
)
def test_malformed_credentials_are_refused(client, downloads, change):
    response = client.post("/ndre_analysis", json=BODY, headers={**HEADERS, **change})

    assert response.status_code == 400
    assert downloads == []


def test_check_opens_a_session(client, sessions):
    assert client.post("/credentials/check", headers=HEADERS).status_code == 204
    assert client.post("/credentials/check").status_code == 401
    assert len(sessions) == 1


def test_rejected_credentials_are_explained_and_never_logged(client, monkeypatch, caplog):
    def reject(config):
        raise InvalidClientError()

    monkeypatch.setattr(sentinel_client, "SentinelHubSession", reject)
    with caplog.at_level(logging.DEBUG):
        response = client.post("/ndre_analysis", json=BODY, headers=HEADERS)

    assert response.status_code == 401
    assert response.get_json()["code"] == "CREDENTIALS_REJECTED"
    assert SECRET not in caplog.text + response.get_data(as_text=True)


def test_account_without_units_is_explained(client, downloads, monkeypatch):
    response = requests.Response()
    response.status_code = 403
    error = DownloadFailedException(
        "forbidden", request_exception=requests.HTTPError(response=response)
    )

    def refuse(self, requests, max_threads):
        raise error

    monkeypatch.setattr(sentinel_client.SentinelHubDownloadClient, "download", refuse)
    result = client.post("/ndre_analysis", json=BODY, headers=HEADERS)

    assert result.status_code == 403
    assert result.get_json()["code"] == "ACCOUNT_REFUSED"


def test_servers_provider_is_configurable(monkeypatch):
    monkeypatch.setenv("SH_CLIENT_ID", "server")
    monkeypatch.setenv("SH_CLIENT_SECRET", "secret")
    monkeypatch.setenv("SH_PROVIDER", "copernicus")

    assert get_sentinel_hub_config().sh_base_url == PROVIDERS["copernicus"].base_url
