"""Sentinel Hub credentials of the server and of its visitors."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import lru_cache

from dotenv import load_dotenv
from sentinelhub import SHConfig

from terrascope.paths import PROJECT_ROOT
from terrascope.utils.errors import ConfigurationError, CredentialsRequiredError

ENV_FILE = PROJECT_ROOT / ".env"

DEFAULT_PROVIDER = "sentinelhub"

_REQUIRED_VARS = ("SH_CLIENT_ID", "SH_CLIENT_SECRET")


@dataclass(frozen=True)
class Provider:
    """A deployment of the Sentinel Hub API."""

    base_url: str
    token_url: str


PROVIDERS: Mapping[str, Provider] = {
    "sentinelhub": Provider(
        "https://services.sentinel-hub.com",
        "https://services.sentinel-hub.com/auth/realms/main/protocol/openid-connect/token",
    ),
    "copernicus": Provider(
        "https://sh.dataspace.copernicus.eu",
        "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token",
    ),
}


@dataclass(frozen=True)
class Credentials:
    """An OAuth client registered with one of the :data:`PROVIDERS`."""

    provider: str
    client_id: str
    client_secret: str = field(repr=False)

    def to_config(self) -> SHConfig:
        """Build a configuration without reading the on-disk sentinelhub profile."""
        provider = PROVIDERS[self.provider]
        config = SHConfig(use_defaults=True)
        config.sh_base_url = provider.base_url
        config.sh_token_url = provider.token_url
        config.sh_client_id = self.client_id
        config.sh_client_secret = self.client_secret
        return config


@lru_cache(maxsize=1)
def get_sentinel_hub_config() -> SHConfig:
    """Build the server's own Sentinel Hub configuration once per process.

    Values come from environment variables, optionally seeded from the project's
    ``.env`` file. Variables already present in the environment take precedence.

    Raises:
        CredentialsRequiredError: If the server has no credentials of its own.
        ConfigurationError: If a credential is missing or the provider is unknown.
    """
    load_dotenv(ENV_FILE, override=False)

    missing = [name for name in _REQUIRED_VARS if not os.environ.get(name)]
    if len(missing) == len(_REQUIRED_VARS):
        raise CredentialsRequiredError()
    if missing:
        raise ConfigurationError(
            f"Sentinel Hub kimlik bilgileri eksik: {', '.join(missing)}. "
            ".env.example dosyasını .env olarak kopyalayıp doldurun."
        )
    provider = os.environ.get("SH_PROVIDER") or DEFAULT_PROVIDER
    if provider not in PROVIDERS:
        raise ConfigurationError(f"SH_PROVIDER şunlardan biri olmalı: {', '.join(PROVIDERS)}.")

    credentials = Credentials(provider, os.environ["SH_CLIENT_ID"], os.environ["SH_CLIENT_SECRET"])
    config = credentials.to_config()
    config.instance_id = os.environ.get("SH_INSTANCE_ID", "")
    return config
