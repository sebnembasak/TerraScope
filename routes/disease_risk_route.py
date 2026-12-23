from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

from routes.reports import commented_response
from routes.schemas import DateRangeRequest, parse_body
from services.disease_risk_service import disease_risk_analysis

bp = Blueprint("disease_risk", __name__)


@bp.get("/disease_risk")
def disease_risk_page() -> ResponseReturnValue:
    return render_template("disease_risk_analysis.html")


@bp.post("/disease_risk")
def disease_risk() -> ResponseReturnValue:
    params = parse_body(DateRangeRequest)
    result = disease_risk_analysis(
        params.area, params.start_date.isoformat(), params.end_date.isoformat()
    )
    return commented_response(result)
