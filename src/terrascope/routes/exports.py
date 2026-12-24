"""Downloads of an analysis: its report as PDF and its maps as GeoTIFF."""

from __future__ import annotations

from datetime import date
from io import BytesIO
from typing import Any

from flask import Response, send_file

from terrascope.analyses.charts import MapImage
from terrascope.exports.blocks import blocks_from_commentary, blocks_from_report
from terrascope.exports.geotiff import geotiff_archive
from terrascope.exports.pdf import render_pdf
from terrascope.routes.schemas import AnalysisRequest
from terrascope.services.results import AnalysisResult

_DATE_LABELS = {
    "start_date": "Başlangıç tarihi",
    "end_date": "Bitiş tarihi",
    "start_date_1": "1. dönem başlangıcı",
    "end_date_1": "1. dönem bitişi",
    "start_date_2": "2. dönem başlangıcı",
    "end_date_2": "2. dönem bitişi",
    "fire_date": "Yangın tarihi",
    "current_date": "Güncel durum tarihi",
    "historical_start_date": "Geçmiş dönem başlangıcı",
    "historical_end_date": "Geçmiş dönem bitişi",
}


def _request_details(params: AnalysisRequest) -> list[str]:
    west, south, east, north = params.area.bbox
    dates = [
        f"{label}: {value:%d.%m.%Y}"
        for name, label in _DATE_LABELS.items()
        if isinstance(value := getattr(params, name, None), date)
    ]
    return [
        f"Alan: {params.area.area_km2:.3g} km². "
        f"Merkez: {(south + north) / 2:.5f} enlem, {(west + east) / 2:.5f} boylam.",
        ", ".join(dates),
    ]


def _pdf(params: AnalysisRequest, body: dict[str, Any]) -> bytes:
    if "report_html" in body:
        blocks = blocks_from_report(body["report_html"])
    else:
        blocks = blocks_from_commentary(body["commentary"], body["charts"].values())
    return render_pdf(blocks, _request_details(params))


def _maps(params: AnalysisRequest, result: AnalysisResult[Any]) -> bytes:
    maps = [chart for chart in result.charts.values() if isinstance(chart, MapImage)]
    return geotiff_archive(maps, params.area.bbox)


def export_response(
    kind: str,
    name: str,
    params: AnalysisRequest,
    result: AnalysisResult[Any],
    body: dict[str, Any],
) -> Response:
    """Return an analysis as a file.

    Args:
        kind: ``"pdf"`` or ``"geotiff"``.
        name: Name of the analysis, used for the file.
        params: Validated request.
        result: Outcome of the analysis.
        body: JSON body the page receives for the same outcome.
    """
    if kind == "pdf":
        content, mimetype, extension = _pdf(params, body), "application/pdf", "pdf"
    else:
        content, mimetype, extension = _maps(params, result), "application/zip", "zip"
    return send_file(
        BytesIO(content),
        mimetype=mimetype,
        as_attachment=True,
        download_name=f"terrascope_{name}.{extension}",
    )
