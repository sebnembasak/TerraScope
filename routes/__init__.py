"""HTTP layer: one blueprint per page or analysis endpoint."""

from __future__ import annotations

from flask import Blueprint, Flask


def _blueprints() -> tuple[Blueprint, ...]:
    # Imported lazily so that the plotting backend is configured before services load pyplot.
    from routes import (
        agricultural_analysis_routes,
        contact_routes,
        data_analysis_routes,
        disease_risk_route,
        education_routes,
        fire_analysis_routes,
        get_satellite_image_routes,
        green_city_routes,
        health_routes,
        home_routes,
        moisture_analysis_route,
        ndre_analysis_route,
        ndvi_anomaly_route,
        parcel_risk_route,
        yield_forecast_route,
    )

    return (
        home_routes.bp,
        education_routes.bp,
        contact_routes.bp,
        data_analysis_routes.bp,
        health_routes.bp,
        get_satellite_image_routes.bp,
        agricultural_analysis_routes.bp,
        disease_risk_route.bp,
        fire_analysis_routes.bp,
        green_city_routes.bp,
        moisture_analysis_route.bp,
        ndre_analysis_route.bp,
        ndvi_anomaly_route.bp,
        parcel_risk_route.bp,
        yield_forecast_route.bp,
    )


def register_blueprints(app: Flask) -> None:
    """Register every blueprint of the application on ``app``."""
    for blueprint in _blueprints():
        app.register_blueprint(blueprint)
