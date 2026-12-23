"""HTTP layer: pages, analysis endpoints and their request and response formats."""

from __future__ import annotations

from flask import Flask


def register_blueprints(app: Flask) -> None:
    """Register every blueprint of the application on ``app``."""
    # Imported lazily so that the plotting backend is configured before services load pyplot.
    from routes import analyses, health, pages, satellite_image

    for module in (pages, health, satellite_image, analyses):
        app.register_blueprint(module.bp)
