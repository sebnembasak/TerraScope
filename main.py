"""Application factory and development entry point."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import matplotlib

# Must run before any module imports pyplot; the server has no display.
matplotlib.use("Agg")

from flask import Flask
from flask_cors import CORS

from config.settings import load_config
from routes import register_blueprints
from routes.error_handlers import register_error_handlers
from utils.logging_config import configure_logging


def create_app(overrides: Mapping[str, Any] | None = None, *, env: str | None = None) -> Flask:
    """Create and configure a TerraScope application instance.

    Args:
        overrides: Settings applied on top of the selected profile.
        env: Profile name; defaults to the ``TERRASCOPE_ENV`` environment variable.

    Returns:
        The configured Flask application.
    """
    app = Flask(__name__)
    app.config.update(load_config(env))
    if overrides:
        app.config.update(overrides)

    configure_logging(app.config["LOG_LEVEL"])

    if app.config["CORS_ORIGINS"]:
        CORS(app, origins=app.config["CORS_ORIGINS"])

    register_blueprints(app)
    register_error_handlers(app)
    return app


if __name__ == "__main__":
    application = create_app()
    application.run(debug=application.config["DEBUG"])
