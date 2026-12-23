from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

from routes.reports import commented_response
from routes.schemas import YieldForecastRequest, parse_body
from services.yield_forecast_service import YieldForecastService

bp = Blueprint("yield_forecast_analysis", __name__)


@bp.get("/yield_forecast_analysis")
def yield_forecast_page() -> ResponseReturnValue:
    return render_template("yield_forecast_analysis.html")


@bp.post("/yield_forecast_analysis")
def yield_forecast_analysis() -> ResponseReturnValue:
    params = parse_body(YieldForecastRequest)
    result = YieldForecastService().analyze_yield_gap(
        params.area,
        params.current_date.isoformat(),
        params.historical_start_date.isoformat(),
        params.historical_end_date.isoformat(),
    )
    return commented_response(result)
