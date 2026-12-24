"""HTTP layer: pages, analysis endpoints and their request and response formats."""

from __future__ import annotations

from flask import Flask

from terrascope.routes import analyses, credentials, health, pages, satellite_image


def register_blueprints(app: Flask) -> None:
    """Register every blueprint of the application on ``app``."""
    for module in (pages, health, satellite_image, analyses, credentials):
        app.register_blueprint(module.bp)
