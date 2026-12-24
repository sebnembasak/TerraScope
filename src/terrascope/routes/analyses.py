"""Pages and JSON endpoints of the analyses.

Every analysis shares one URL: ``GET`` renders its page and ``POST`` validates the request,
runs the service and returns the result.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from flask import Blueprint, jsonify, render_template
from flask.typing import ResponseReturnValue

from terrascope.core.recorded_imagery import RecordedImagery
from terrascope.routes.imagery import current_imagery
from terrascope.routes.reports import commented_payload, report_payload
from terrascope.routes.schemas import (
    AnalysisRequest,
    DateRangeRequest,
    FireAnalysisRequest,
    GreenCityRequest,
    MoistureRequest,
    NdviAnomalyRequest,
    ParcelAnalysisRequest,
    YieldForecastRequest,
    parse_body,
)
from terrascope.samples import SAMPLE_REQUESTS, recording_path
from terrascope.services.agricultural_analysis_service import (
    AgriculturalAnalysisService,
    AgriculturalStats,
)
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.fire_analysis_service import FireAnalysisService, FireStats
from terrascope.services.green_city_service import GreenCityService, LandCoverStats
from terrascope.services.moisture_analysis_service import MoistureAnalysisService, MoistureStats
from terrascope.services.ndre_analysis_service import NdreAnalysisService, NdreStats
from terrascope.services.ndvi_anomaly_service import ChangeStats, NdviAnomalyService
from terrascope.services.parcel_analysis_service import ParcelAnalysisService, ParcelAnalysisStats
from terrascope.services.plant_stress_service import PlantStressService, PlantStressStats
from terrascope.services.results import AnalysisResult, CommentedResult
from terrascope.services.yield_forecast_service import YieldForecastService, YieldGapStats

bp = Blueprint("analyses", __name__)


def _analysis[ServiceT: BaseAnalysisService, RequestT: AnalysisRequest, ResultT](
    name: str,
    service: type[ServiceT],
    *,
    page: str,
    schema: type[RequestT],
    respond: Callable[[ResultT], dict[str, Any]],
) -> Callable[[Callable[[ServiceT, RequestT], ResultT]], Callable[[ServiceT, RequestT], ResultT]]:
    """Register the decorated function as the analysis served at ``/<name>``.

    The endpoints are ``analyses.<name>_page`` for the page, ``analyses.<name>`` for the result and
    ``analyses.<name>_sample`` for the result of the ready-made example.

    Args:
        name: URL path and endpoint name.
        service: Analysis class; the decorated function receives an instance of it.
        page: Template of the page.
        schema: Request schema; the decorated function receives a validated instance.
        respond: Turns the result into the response body.
    """

    def register(
        run: Callable[[ServiceT, RequestT], ResultT],
    ) -> Callable[[ServiceT, RequestT], ResultT]:
        def show_page() -> ResponseReturnValue:
            return render_template(page)

        def analyse() -> ResponseReturnValue:
            params = parse_body(schema)
            return jsonify(respond(run(service(current_imagery()), params)))

        def show_sample() -> ResponseReturnValue:
            sample = SAMPLE_REQUESTS[name]
            imagery = RecordedImagery(recording_path(name))
            result = run(service(imagery), schema.model_validate(sample))
            return jsonify({**respond(result), "request": sample})

        bp.add_url_rule(f"/{name}", f"{name}_page", show_page, methods=["GET"])
        bp.add_url_rule(f"/{name}", name, analyse, methods=["POST"])
        bp.add_url_rule(f"/{name}/sample", f"{name}_sample", show_sample, methods=["POST"])
        return run

    return register


def _report[StatsT](template: str) -> Callable[[AnalysisResult[StatsT]], dict[str, Any]]:
    return lambda result: report_payload(template, result)


@_analysis(
    "agricultural_analysis",
    AgriculturalAnalysisService,
    page="agricultural_analysis.html",
    schema=DateRangeRequest,
    respond=_report("agricultural.html"),
)
def _agricultural(
    service: AgriculturalAnalysisService, params: DateRangeRequest
) -> AnalysisResult[AgriculturalStats]:
    return service.analyze(params.area, params.start_date, params.end_date)


@_analysis(
    "fire_analysis",
    FireAnalysisService,
    page="fire_analysis.html",
    schema=FireAnalysisRequest,
    respond=_report("fire.html"),
)
def _fire(service: FireAnalysisService, params: FireAnalysisRequest) -> AnalysisResult[FireStats]:
    return service.analyze(params.area, params.fire_date)


@_analysis(
    "green_city_analysis",
    GreenCityService,
    page="green_city_analysis.html",
    schema=GreenCityRequest,
    respond=_report("green_city.html"),
)
def _green_city(
    service: GreenCityService, params: GreenCityRequest
) -> AnalysisResult[LandCoverStats]:
    return service.analyze(params.area, params.start_date, params.end_date, params.mode)


@_analysis(
    "parcel_analysis",
    ParcelAnalysisService,
    page="parcel_analysis.html",
    schema=ParcelAnalysisRequest,
    respond=_report("parcel.html"),
)
def _parcel_analysis(
    service: ParcelAnalysisService, params: ParcelAnalysisRequest
) -> AnalysisResult[ParcelAnalysisStats]:
    return service.analyze(params.area, params.crop_type, params.end_date, params.same_crop_years)


@_analysis(
    "plant_stress",
    PlantStressService,
    page="plant_stress.html",
    schema=DateRangeRequest,
    respond=commented_payload,
)
def _plant_stress(
    service: PlantStressService, params: DateRangeRequest
) -> CommentedResult[PlantStressStats]:
    return service.analyze(params.area, params.start_date, params.end_date)


@_analysis(
    "moisture_analysis",
    MoistureAnalysisService,
    page="moisture_analysis.html",
    schema=MoistureRequest,
    respond=commented_payload,
)
def _moisture(
    service: MoistureAnalysisService, params: MoistureRequest
) -> CommentedResult[MoistureStats]:
    return service.analyze(params.area, params.start_date, params.end_date, params.contamination)


@_analysis(
    "ndre_analysis",
    NdreAnalysisService,
    page="ndre_analysis.html",
    schema=DateRangeRequest,
    respond=commented_payload,
)
def _ndre(service: NdreAnalysisService, params: DateRangeRequest) -> CommentedResult[NdreStats]:
    return service.analyze(params.area, params.start_date, params.end_date)


@_analysis(
    "ndvi_anomaly",
    NdviAnomalyService,
    page="ndvi_anomaly.html",
    schema=NdviAnomalyRequest,
    respond=commented_payload,
)
def _ndvi_anomaly(
    service: NdviAnomalyService, params: NdviAnomalyRequest
) -> CommentedResult[ChangeStats]:
    return service.analyze(
        params.area,
        params.start_date_1,
        params.end_date_1,
        params.start_date_2,
        params.end_date_2,
        method=params.method,
        contamination=params.contamination,
    )


@_analysis(
    "yield_forecast_analysis",
    YieldForecastService,
    page="yield_forecast_analysis.html",
    schema=YieldForecastRequest,
    respond=commented_payload,
)
def _yield_forecast(
    service: YieldForecastService, params: YieldForecastRequest
) -> CommentedResult[YieldGapStats]:
    return service.analyze(
        params.area, params.current_date, params.historical_start_date, params.historical_end_date
    )
