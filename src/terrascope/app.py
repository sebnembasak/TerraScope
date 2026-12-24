"""Application factory."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from flask import Flask
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

from terrascope.config.settings import load_config
from terrascope.core.imagery import ImagerySource
from terrascope.routes import register_blueprints
from terrascope.routes.concurrency import init_concurrency
from terrascope.routes.error_handlers import register_error_handlers
from terrascope.routes.imagery import EXTENSION_KEY
from terrascope.routes.rate_limit import init_rate_limit
from terrascope.routes.security_headers import init_security_headers
from terrascope.utils.logging_config import configure_logging


def create_app(
    overrides: Mapping[str, Any] | None = None,
    *,
    env: str | None = None,
    imagery: ImagerySource | None = None,
) -> Flask:
    """Create and configure a TerraScope application instance.

    Args:
        overrides: Settings applied on top of the selected profile.
        env: Profile name. Defaults to the ``TERRASCOPE_ENV`` environment variable.
        imagery: Source of satellite rasters. Defaults to Sentinel Hub.

    Returns:
        The configured Flask application.
    """
    app = Flask(__name__)
    app.config.update(load_config(env))
    if overrides:
        app.config.update(overrides)

    configure_logging(app.config["LOG_LEVEL"])

    if proxies := app.config["PROXY_COUNT"]:
        app.wsgi_app = ProxyFix(  # type: ignore[method-assign]
            app.wsgi_app, x_for=proxies, x_proto=proxies
        )

    if app.config["CORS_ORIGINS"]:
        CORS(app, origins=app.config["CORS_ORIGINS"])

    if imagery is not None:
        app.extensions[EXTENSION_KEY] = imagery

    init_security_headers(app)
    init_rate_limit(app)
    init_concurrency(app)
    register_blueprints(app)
    register_error_handlers(app)
    return app
