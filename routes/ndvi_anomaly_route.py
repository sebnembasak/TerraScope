from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

from routes.reports import commented_response
from routes.schemas import NdviAnomalyRequest, parse_body
from services.ndvi_anomaly_service import ndvi_anomaly_analysis

bp = Blueprint("ndvi_anomaly", __name__)


@bp.get("/ndvi_anomaly")
def ndvi_anomaly_page() -> ResponseReturnValue:
    return render_template("ndvi_anomaly.html")


@bp.post("/ndvi_anomaly")
def ndvi_anomaly() -> ResponseReturnValue:
    params = parse_body(NdviAnomalyRequest)
    result = ndvi_anomaly_analysis(
        params.area,
        params.start_date_1.isoformat(),
        params.end_date_1.isoformat(),
        params.start_date_2.isoformat(),
        params.end_date_2.isoformat(),
        method=params.method,
        contamination=params.contamination,
    )
    return commented_response(result)
