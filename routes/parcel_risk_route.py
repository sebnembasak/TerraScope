from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

from routes.reports import report_response
from routes.schemas import ParcelRiskRequest, parse_body
from services.parcel_risk_service import AdvancedParcelRiskService

bp = Blueprint("parcel_risk", __name__)


@bp.get("/parcel_risk")
def parcel_risk_page() -> ResponseReturnValue:
    return render_template("parcel_risk_analysis.html")


@bp.post("/parcel_risk")
def parcel_risk() -> ResponseReturnValue:
    params = parse_body(ParcelRiskRequest)
    result = AdvancedParcelRiskService().analyze(params.area, params.crop_type, params.end_date)
    return report_response("parcel_risk.html", result)
