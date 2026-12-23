"""Pages and JSON endpoints of the analyses.

Every analysis shares one URL: ``GET`` renders its page and ``POST`` validates the request,
runs the service and returns the result.
"""

from __future__ import annotations

from collections.abc import Callable

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

from routes.imagery import current_imagery
from routes.reports import commented_response, report_response
from routes.schemas import (
    AnalysisRequest,
    DateRangeRequest,
    FireAnalysisRequest,
    GreenCityRequest,
    MoistureRequest,
    NdviAnomalyRequest,
    ParcelRiskRequest,
    YieldForecastRequest,
    parse_body,
)
from services.agricultural_analysis_service import AgriculturalAnalysisService, AgriculturalStats
from services.disease_risk_service import DiseaseRiskStats, disease_risk_analysis
from services.fire_analysis_service import FireAnalysisService, FireStats
from services.green_city_service import GreenCityService, LandCoverStats
from services.moisture_analysis_service import MoistureStats, moisture_analysis
from services.ndre_analysis_service import NdreStats, ndre_analysis
from services.ndvi_anomaly_service import ChangeStats, ndvi_anomaly_analysis
from services.parcel_risk_service import AdvancedParcelRiskService, ParcelRiskStats
from services.results import AnalysisResult, CommentedResult
from services.yield_forecast_service import YieldForecastService, YieldGapStats

bp = Blueprint("analyses", __name__)


def _analysis[RequestT: AnalysisRequest, ResultT](
    name: str,
    *,
    page: str,
    schema: type[RequestT],
    respond: Callable[[ResultT], ResponseReturnValue],
) -> Callable[[Callable[[RequestT], ResultT]], Callable[[RequestT], ResultT]]:
    """Register the decorated function as the analysis served at ``/<name>``.

    The endpoints are ``analyses.<name>_page`` for the page and ``analyses.<name>`` for the result.

    Args:
        name: URL path and endpoint name.
        page: Template of the page.
        schema: Request schema; the decorated function receives a validated instance.
        respond: Turns the result into the response.
    """

    def register(run: Callable[[RequestT], ResultT]) -> Callable[[RequestT], ResultT]:
        def show_page() -> ResponseReturnValue:
            return render_template(page)

        def analyse() -> ResponseReturnValue:
            return respond(run(parse_body(schema)))

        bp.add_url_rule(f"/{name}", f"{name}_page", show_page, methods=["GET"])
        bp.add_url_rule(f"/{name}", name, analyse, methods=["POST"])
        return run

    return register


def _report[StatsT](template: str) -> Callable[[AnalysisResult[StatsT]], ResponseReturnValue]:
    return lambda result: report_response(template, result)


@_analysis(
    "agricultural_analysis",
    page="agricultural_analysis.html",
    schema=DateRangeRequest,
    respond=_report("agricultural.html"),
)
def _agricultural(params: DateRangeRequest) -> AnalysisResult[AgriculturalStats]:
    return AgriculturalAnalysisService(current_imagery()).analyze(
        params.area, params.start_date, params.end_date
    )


@_analysis(
    "fire_analysis",
    page="fire_analysis.html",
    schema=FireAnalysisRequest,
    respond=_report("fire.html"),
)
def _fire(params: FireAnalysisRequest) -> AnalysisResult[FireStats]:
    return FireAnalysisService(current_imagery()).analyze(params.area, params.fire_date)


@_analysis(
    "green_city_analysis",
    page="green_city_analysis.html",
    schema=GreenCityRequest,
    respond=_report("green_city.html"),
)
def _green_city(params: GreenCityRequest) -> AnalysisResult[LandCoverStats]:
    return GreenCityService(current_imagery()).analyze(
        params.area, params.start_date.isoformat(), params.end_date.isoformat(), params.mode
    )


@_analysis(
    "parcel_risk",
    page="parcel_risk_analysis.html",
    schema=ParcelRiskRequest,
    respond=_report("parcel_risk.html"),
)
def _parcel_risk(params: ParcelRiskRequest) -> AnalysisResult[ParcelRiskStats]:
    return AdvancedParcelRiskService(current_imagery()).analyze(
        params.area, params.crop_type, params.end_date
    )


@_analysis(
    "disease_risk",
    page="disease_risk_analysis.html",
    schema=DateRangeRequest,
    respond=commented_response,
)
def _disease_risk(params: DateRangeRequest) -> CommentedResult[DiseaseRiskStats]:
    return disease_risk_analysis(
        current_imagery(), params.area, params.start_date.isoformat(), params.end_date.isoformat()
    )


@_analysis(
    "moisture_analysis",
    page="moisture_analysis.html",
    schema=MoistureRequest,
    respond=commented_response,
)
def _moisture(params: MoistureRequest) -> CommentedResult[MoistureStats]:
    return moisture_analysis(
        current_imagery(),
        params.area,
        params.start_date.isoformat(),
        params.end_date.isoformat(),
        params.contamination,
    )


@_analysis(
    "ndre_analysis",
    page="ndre_analysis.html",
    schema=DateRangeRequest,
    respond=commented_response,
)
def _ndre(params: DateRangeRequest) -> CommentedResult[NdreStats]:
    return ndre_analysis(
        current_imagery(), params.area, params.start_date.isoformat(), params.end_date.isoformat()
    )


@_analysis(
    "ndvi_anomaly",
    page="ndvi_anomaly.html",
    schema=NdviAnomalyRequest,
    respond=commented_response,
)
def _ndvi_anomaly(params: NdviAnomalyRequest) -> CommentedResult[ChangeStats]:
    return ndvi_anomaly_analysis(
        current_imagery(),
        params.area,
        params.start_date_1.isoformat(),
        params.end_date_1.isoformat(),
        params.start_date_2.isoformat(),
        params.end_date_2.isoformat(),
        method=params.method,
        contamination=params.contamination,
    )


@_analysis(
    "yield_forecast_analysis",
    page="yield_forecast_analysis.html",
    schema=YieldForecastRequest,
    respond=commented_response,
)
def _yield_forecast(params: YieldForecastRequest) -> CommentedResult[YieldGapStats]:
    return YieldForecastService(current_imagery()).analyze_yield_gap(
        params.area,
        params.current_date.isoformat(),
        params.historical_start_date.isoformat(),
        params.historical_end_date.isoformat(),
    )
