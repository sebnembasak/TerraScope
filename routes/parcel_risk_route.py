from __future__ import annotations

from flask import Blueprint, jsonify, render_template
from flask.typing import ResponseReturnValue

from routes.schemas import ParcelRiskRequest, parse_body
from services.parcel_risk_service import AdvancedParcelRiskService

bp = Blueprint("parcel_risk", __name__)


@bp.get("/parcel_risk")
def parcel_risk_page() -> ResponseReturnValue:
    return render_template("parcel_risk_analysis.html")


@bp.post("/parcel_risk")
def parcel_risk() -> ResponseReturnValue:
    params = parse_body(ParcelRiskRequest)
    result = AdvancedParcelRiskService().analyze_parcel(
        bbox=params.bbox, crop_type=params.crop_type, date=params.end_date.isoformat()
    )
    return jsonify(result)
