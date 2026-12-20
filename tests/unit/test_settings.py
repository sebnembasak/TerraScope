from __future__ import annotations

import pytest

from config.settings import load_config
from utils.errors import ConfigurationError


def test_development_is_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TERRASCOPE_ENV", raising=False)
    assert load_config()["DEBUG"] is True


def test_production_requires_secret_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TERRASCOPE_SECRET_KEY", raising=False)
    with pytest.raises(ConfigurationError):
        load_config("production")


def test_production_reads_overrides_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TERRASCOPE_SECRET_KEY", "s3cret")
    monkeypatch.setenv("TERRASCOPE_CORS_ORIGINS", "https://a.example, https://b.example")

    settings = load_config("production")

    assert settings["DEBUG"] is False
    assert settings["SECRET_KEY"] == "s3cret"
    assert settings["CORS_ORIGINS"] == ["https://a.example", "https://b.example"]


def test_unknown_profile_is_rejected() -> None:
    with pytest.raises(ConfigurationError):
        load_config("staging")
