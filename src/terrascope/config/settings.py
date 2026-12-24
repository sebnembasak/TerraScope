"""Environment-specific Flask settings.

The active profile is chosen with ``TERRASCOPE_ENV`` (``development``, ``testing`` or
``production``. Default ``development``). Individual values can be overridden with the
``TERRASCOPE_*`` variables read in :func:`load_config`.
"""

from __future__ import annotations

import os
from typing import Any

from limits import parse_many

from terrascope.utils.errors import ConfigurationError

_DEV_ONLY_SECRET = "dev-only-insecure-key"

_COMMON: dict[str, Any] = {
    "DEBUG": False,
    "TESTING": False,
    "LOG_LEVEL": "INFO",
    "MAX_CONTENT_LENGTH": 1 * 1024 * 1024,
    "JSON_SORT_KEYS": False,
    "RATE_LIMIT": "",
    "DAILY_UNITS": 0,
    "PROXY_COUNT": 0,
    "MAX_ANALYSES": 0,
    "ANALYSIS_WAIT_SECONDS": 30,
}

_PROFILES: dict[str, dict[str, Any]] = {
    "development": {"DEBUG": True, "LOG_LEVEL": "DEBUG", "SECRET_KEY": _DEV_ONLY_SECRET},
    "testing": {"TESTING": True, "LOG_LEVEL": "WARNING", "SECRET_KEY": "testing-key"},
    # Not derived from measured traffic. Adjust to the Sentinel Hub plan.
    "production": {
        "RATE_LIMIT": "10 per minute; 60 per hour",
        "DAILY_UNITS": 1000,
        "MAX_ANALYSES": 2,
    },
}


def _split_csv(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def _read_count(variable: str, default: int) -> int:
    raw = os.environ.get(variable) or str(default)
    if not raw.isdecimal():
        raise ConfigurationError(f"{variable} negatif olmayan bir tam sayı olmalı.")
    return int(raw)


def _read_rate_limit(default: str) -> str:
    raw = os.environ.get("TERRASCOPE_RATE_LIMIT") or default
    if raw in ("", "0"):
        return ""
    try:
        parse_many(raw)
    except ValueError as exc:
        # The limiter itself only logs a malformed limit and then lets every request through.
        raise ConfigurationError(
            "TERRASCOPE_RATE_LIMIT '10 per minute; 60 per hour' biçiminde olmalı."
        ) from exc
    return raw


def load_config(name: str | None = None) -> dict[str, Any]:
    """Build the settings mapping for a profile.

    Args:
        name: Profile name. Falls back to ``TERRASCOPE_ENV`` and then to ``development``.

    Returns:
        Upper-case settings ready for ``app.config.update``.

    Raises:
        ConfigurationError: If the profile is unknown, a limit is malformed or production has no
            secret key.
    """
    profile_name = (name or os.environ.get("TERRASCOPE_ENV") or "development").lower()
    if profile_name not in _PROFILES:
        raise ConfigurationError(f"Bilinmeyen ortam profili: {profile_name!r}.")

    settings = {**_COMMON, **_PROFILES[profile_name]}
    if secret := os.environ.get("TERRASCOPE_SECRET_KEY"):
        settings["SECRET_KEY"] = secret
    if log_level := os.environ.get("TERRASCOPE_LOG_LEVEL"):
        settings["LOG_LEVEL"] = log_level
    settings["CORS_ORIGINS"] = _split_csv(os.environ.get("TERRASCOPE_CORS_ORIGINS", ""))
    settings["RATE_LIMIT"] = _read_rate_limit(settings["RATE_LIMIT"])
    settings["DAILY_UNITS"] = _read_count("TERRASCOPE_DAILY_UNITS", settings["DAILY_UNITS"])
    settings["PROXY_COUNT"] = _read_count("TERRASCOPE_PROXY_COUNT", settings["PROXY_COUNT"])
    settings["MAX_ANALYSES"] = _read_count("TERRASCOPE_MAX_ANALYSES", settings["MAX_ANALYSES"])

    if profile_name == "production" and not settings.get("SECRET_KEY"):
        raise ConfigurationError("Üretim ortamında TERRASCOPE_SECRET_KEY tanımlanmalıdır.")
    return settings
