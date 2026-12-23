from __future__ import annotations

import pytest

from terrascope.config.settings import load_config
from terrascope.utils.errors import ConfigurationError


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


def test_debug_logging_never_emits_oauth_tokens():
    import logging

    from terrascope.utils.logging_config import configure_logging

    configure_logging("DEBUG")

    for name in ("oauthlib", "requests_oauthlib", "requests_oauthlib.oauth2_session"):
        assert not logging.getLogger(name).isEnabledFor(logging.DEBUG)
