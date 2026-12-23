from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

from routes.reports import report_response
from routes.schemas import FireAnalysisRequest, parse_body
from services.fire_analysis_service import FireAnalysisService

bp = Blueprint("fire_analysis", __name__)


@bp.get("/fire_analysis")
def fire_analysis_page() -> ResponseReturnValue:
    return render_template("fire_analysis.html")


@bp.post("/fire_analysis")
def fire_analysis() -> ResponseReturnValue:
    params = parse_body(FireAnalysisRequest)
    result = FireAnalysisService().analyze(params.area, params.fire_date)
    return report_response("fire.html", result)
