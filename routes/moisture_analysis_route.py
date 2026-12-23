from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

from routes.reports import commented_response
from routes.schemas import MoistureRequest, parse_body
from services.moisture_analysis_service import moisture_analysis

bp = Blueprint("moisture_analysis", __name__)


@bp.get("/moisture_analysis")
def moisture_analysis_page() -> ResponseReturnValue:
    return render_template("moisture_analysis.html")


@bp.post("/moisture_analysis")
def moisture_analysis_endpoint() -> ResponseReturnValue:
    params = parse_body(MoistureRequest)
    result = moisture_analysis(
        params.area,
        params.start_date.isoformat(),
        params.end_date.isoformat(),
        params.contamination,
    )
    return commented_response(result)
