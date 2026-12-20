from __future__ import annotations

from flask import Blueprint, jsonify, render_template
from flask.typing import ResponseReturnValue

from routes.schemas import GreenCityRequest, parse_body
from services.green_city_service import GreenCityService

bp = Blueprint("green_city_analysis", __name__)


@bp.get("/green_city_analysis")
def green_city_page() -> ResponseReturnValue:
    return render_template("green_city_analysis.html")


@bp.post("/green_city_analysis")
def green_city_analysis() -> ResponseReturnValue:
    params = parse_body(GreenCityRequest)
    html = GreenCityService().analyze(
        params.area, params.start_date.isoformat(), params.end_date.isoformat(), params.mode
    )
    return jsonify({"analysis_html": html})
