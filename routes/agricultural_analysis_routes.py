from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

from routes.reports import report_response
from routes.schemas import DateRangeRequest, parse_body
from services.agricultural_analysis_service import AgriculturalAnalysisService

bp = Blueprint("agricultural_analysis", __name__)


@bp.get("/agricultural_analysis")
def agricultural_analysis_page() -> ResponseReturnValue:
    return render_template("agricultural_analysis.html")


@bp.post("/agricultural_analysis")
def agricultural_analysis() -> ResponseReturnValue:
    params = parse_body(DateRangeRequest)
    result = AgriculturalAnalysisService().analyze(params.area, params.start_date, params.end_date)
    return report_response("agricultural.html", result)
