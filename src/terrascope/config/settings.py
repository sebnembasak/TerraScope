"""Environment-specific Flask settings.

The active profile is chosen with ``TERRASCOPE_ENV`` (``development``, ``testing`` or
``production``; default ``development``). Individual values can be overridden with the
``TERRASCOPE_*`` variables read in :func:`load_config`.
"""

from __future__ import annotations

import os
from typing import Any

from terrascope.utils.errors import ConfigurationError

_DEV_ONLY_SECRET = "dev-only-insecure-key"

_COMMON: dict[str, Any] = {
    "DEBUG": False,
    "TESTING": False,
    "LOG_LEVEL": "INFO",
    "MAX_CONTENT_LENGTH": 1 * 1024 * 1024,
    "JSON_SORT_KEYS": False,
}

_PROFILES: dict[str, dict[str, Any]] = {
    "development": {"DEBUG": True, "LOG_LEVEL": "DEBUG", "SECRET_KEY": _DEV_ONLY_SECRET},
    "testing": {"TESTING": True, "LOG_LEVEL": "WARNING", "SECRET_KEY": "testing-key"},
    "production": {},
}


def _split_csv(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def load_config(name: str | None = None) -> dict[str, Any]:
    """Build the settings mapping for a profile.

    Args:
        name: Profile name. Falls back to ``TERRASCOPE_ENV`` and then to ``development``.

    Returns:
        Upper-case settings ready for ``app.config.update``.

    Raises:
        ConfigurationError: If the profile is unknown or production has no secret key.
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

    if profile_name == "production" and not settings.get("SECRET_KEY"):
        raise ConfigurationError("Üretim ortamında TERRASCOPE_SECRET_KEY tanımlanmalıdır.")
    return settings
