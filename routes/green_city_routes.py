from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

from routes.reports import report_response
from routes.schemas import GreenCityRequest, parse_body
from services.green_city_service import GreenCityService

bp = Blueprint("green_city_analysis", __name__)


@bp.get("/green_city_analysis")
def green_city_page() -> ResponseReturnValue:
    return render_template("green_city_analysis.html")


@bp.post("/green_city_analysis")
def green_city_analysis() -> ResponseReturnValue:
    params = parse_body(GreenCityRequest)
    result = GreenCityService().analyze(
        params.area, params.start_date.isoformat(), params.end_date.isoformat(), params.mode
    )
    return report_response("green_city.html", result)
