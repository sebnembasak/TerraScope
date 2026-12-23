"""Sentinel Hub credentials loaded from the environment."""

from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv
from sentinelhub import SHConfig

from terrascope.paths import PROJECT_ROOT
from terrascope.utils.errors import ConfigurationError

ENV_FILE = PROJECT_ROOT / ".env"

_REQUIRED_VARS = ("SH_CLIENT_ID", "SH_CLIENT_SECRET")


@lru_cache(maxsize=1)
def get_sentinel_hub_config() -> SHConfig:
    """Build the Sentinel Hub configuration once per process.

    Values come from environment variables, optionally seeded from the project's
    ``.env`` file. Variables already present in the environment take precedence.
    The on-disk sentinelhub profile is neither read nor written, so credentials
    never leave the environment.

    Returns:
        Configuration holding the OAuth client credentials.

    Raises:
        ConfigurationError: If a required credential is missing.
    """
    load_dotenv(ENV_FILE, override=False)

    missing = [name for name in _REQUIRED_VARS if not os.environ.get(name)]
    if missing:
        raise ConfigurationError(
            f"Sentinel Hub kimlik bilgileri eksik: {', '.join(missing)}. "
            ".env.example dosyasını .env olarak kopyalayıp doldurun."
        )

    config = SHConfig(use_defaults=True)
    config.sh_client_id = os.environ["SH_CLIENT_ID"]
    config.sh_client_secret = os.environ["SH_CLIENT_SECRET"]
    config.instance_id = os.environ.get("SH_INSTANCE_ID", "")
    return config
