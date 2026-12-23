from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from terrascope.core import credentials
from terrascope.core.credentials import get_sentinel_hub_config
from terrascope.utils.errors import ConfigurationError

_VARS = ("SH_CLIENT_ID", "SH_CLIENT_SECRET", "SH_INSTANCE_ID")


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    for name in _VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(credentials, "ENV_FILE", tmp_path / ".env")
    get_sentinel_hub_config.cache_clear()
    yield
    get_sentinel_hub_config.cache_clear()


def test_reads_credentials_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SH_CLIENT_ID", "client-id")
    monkeypatch.setenv("SH_CLIENT_SECRET", "client-secret")
    monkeypatch.setenv("SH_INSTANCE_ID", "instance-id")

    config = get_sentinel_hub_config()

    assert config.sh_client_id == "client-id"
    assert config.sh_client_secret == "client-secret"
    assert config.instance_id == "instance-id"


def test_instance_id_is_optional(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SH_CLIENT_ID", "client-id")
    monkeypatch.setenv("SH_CLIENT_SECRET", "client-secret")

    assert get_sentinel_hub_config().instance_id == ""


def test_missing_credentials_raise_configuration_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SH_CLIENT_ID", "client-id")

    with pytest.raises(ConfigurationError, match="SH_CLIENT_SECRET"):
        get_sentinel_hub_config()


def test_config_is_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SH_CLIENT_ID", "client-id")
    monkeypatch.setenv("SH_CLIENT_SECRET", "client-secret")

    assert get_sentinel_hub_config() is get_sentinel_hub_config()


def test_env_file_does_not_override_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("SH_CLIENT_ID=from-file\nSH_CLIENT_SECRET=secret-from-file\n")
    monkeypatch.setattr(credentials, "ENV_FILE", env_file)
    monkeypatch.setenv("SH_CLIENT_ID", "from-env")

    config = get_sentinel_hub_config()

    assert config.sh_client_id == "from-env"
    assert config.sh_client_secret == "secret-from-file"


def test_does_not_write_sentinelhub_profile(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("SH_CLIENT_ID", "client-id")
    monkeypatch.setenv("SH_CLIENT_SECRET", "client-secret")

    get_sentinel_hub_config()

    assert not (tmp_path / ".config" / "sentinelhub").exists()
