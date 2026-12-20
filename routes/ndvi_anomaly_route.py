from __future__ import annotations

from flask import Blueprint, jsonify, render_template
from flask.typing import ResponseReturnValue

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
        params.bbox,
        params.start_date_1.isoformat(),
        params.end_date_1.isoformat(),
        params.start_date_2.isoformat(),
        params.end_date_2.isoformat(),
        method=params.method,
        contamination=params.contamination,
    )
    return jsonify(result)
