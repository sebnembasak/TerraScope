from __future__ import annotations

from flask import Blueprint, jsonify, render_template
from flask.typing import ResponseReturnValue

from routes.schemas import FireAnalysisRequest, parse_body
from services.fire_analysis_service import FireAnalysisService

bp = Blueprint("fire_analysis", __name__)


@bp.get("/fire_analysis")
def fire_analysis_page() -> ResponseReturnValue:
    return render_template("fire_analysis.html")


@bp.post("/fire_analysis")
def fire_analysis() -> ResponseReturnValue:
    params = parse_body(FireAnalysisRequest)
    html = FireAnalysisService().analyze(params.bbox, params.fire_date.isoformat())
    return jsonify({"fire_analysis_results": html})
