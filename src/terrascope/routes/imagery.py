"""Access to the imagery source of the running application."""

from __future__ import annotations

from flask import current_app, request

from terrascope.core.credentials import DEFAULT_PROVIDER, PROVIDERS, Credentials
from terrascope.core.imagery import ImagerySource
from terrascope.core.sentinel_client import SentinelClient
from terrascope.core.unit_budget import UnitBudget
from terrascope.utils.errors import InvalidRequestError

EXTENSION_KEY = "terrascope_imagery"

PROVIDER_HEADER = "X-Sentinel-Provider"
CLIENT_ID_HEADER = "X-Sentinel-Client-Id"
CLIENT_SECRET_HEADER = "X-Sentinel-Client-Secret"

_MAX_CREDENTIAL_LENGTH = 256


def visitor_credentials() -> Credentials | None:
    """Return the credentials sent with the current request, or ``None`` without any.

    Raises:
        InvalidRequestError: If they are incomplete or malformed.
    """
    client_id = request.headers.get(CLIENT_ID_HEADER, "").strip()
    client_secret = request.headers.get(CLIENT_SECRET_HEADER, "").strip()
    if not client_id and not client_secret:
        return None
    if not client_id or not client_secret:
        raise InvalidRequestError("İstemci kimliği ve istemci parolası birlikte girilmelidir.")
    if max(len(client_id), len(client_secret)) > _MAX_CREDENTIAL_LENGTH:
        raise InvalidRequestError("Anahtar çok uzun. Kopyaladığınız değeri kontrol edin.")
    provider = request.headers.get(PROVIDER_HEADER, DEFAULT_PROVIDER)
    if provider not in PROVIDERS:
        raise InvalidRequestError(f"Sağlayıcı şunlardan biri olmalı: {', '.join(PROVIDERS)}.")
    return Credentials(provider, client_id, client_secret)


def current_imagery() -> ImagerySource:
    """Return the imagery source for the current request.

    A visitor's credentials serve only the request that carries them. Without any, the
    application's own source is used: unless ``create_app`` received one, the Sentinel Hub client
    is built on first use and then shared, so that pages and health checks also work without
    credentials.
    """
    if credentials := visitor_credentials():
        return SentinelClient.for_credentials(credentials)

    extensions = current_app.extensions
    if EXTENSION_KEY not in extensions:
        daily_units = current_app.config["DAILY_UNITS"]
        budget = UnitBudget(daily_units) if daily_units else None
        # Keeps the client of whichever concurrent first request stores it first.
        extensions.setdefault(EXTENSION_KEY, SentinelClient.from_env(budget))
    return extensions[EXTENSION_KEY]
