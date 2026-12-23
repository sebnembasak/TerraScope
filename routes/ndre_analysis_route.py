from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

from routes.reports import commented_response
from routes.schemas import DateRangeRequest, parse_body
from services.ndre_analysis_service import ndre_analysis

bp = Blueprint("ndre_analysis", __name__)


@bp.get("/ndre_analysis")
def ndre_analysis_page() -> ResponseReturnValue:
    return render_template("ndre_analysis.html")


@bp.post("/ndre_analysis")
def ndre_analysis_endpoint() -> ResponseReturnValue:
    params = parse_body(DateRangeRequest)
    result = ndre_analysis(params.area, params.start_date.isoformat(), params.end_date.isoformat())
    return commented_response(result)
