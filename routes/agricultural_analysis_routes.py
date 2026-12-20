from __future__ import annotations

from flask import Blueprint, jsonify, render_template
from flask.typing import ResponseReturnValue

from routes.schemas import DateRangeRequest, parse_body
from services.agricultural_analysis_service import AnalysisService

bp = Blueprint("agricultural_analysis", __name__)


@bp.get("/agricultural_analysis")
def agricultural_analysis_page() -> ResponseReturnValue:
    return render_template("agricultural_analysis.html")


@bp.post("/agricultural_analysis")
def agricultural_analysis() -> ResponseReturnValue:
    params = parse_body(DateRangeRequest)
    html = AnalysisService().analyze(
        params.area, params.start_date.isoformat(), params.end_date.isoformat()
    )
    return jsonify({"analysis_html": html})
