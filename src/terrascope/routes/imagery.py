"""Access to the imagery source of the running application."""

from __future__ import annotations

from flask import current_app

from terrascope.core.imagery import ImagerySource
from terrascope.core.sentinel_client import SentinelClient

EXTENSION_KEY = "terrascope_imagery"


def current_imagery() -> ImagerySource:
    """Return the application's imagery source.

    Unless ``create_app`` received one, the Sentinel Hub client is built on first use and then
    shared, so that pages and health checks also work without credentials.
    """
    extensions = current_app.extensions
    if EXTENSION_KEY not in extensions:
        # Keeps the client of whichever concurrent first request stores it first.
        extensions.setdefault(EXTENSION_KEY, SentinelClient.from_env())
    return extensions[EXTENSION_KEY]
