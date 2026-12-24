"""Rendering of analysis results into JSON-ready payloads."""

from __future__ import annotations

from typing import Any

from flask import render_template
from pydantic_core import to_jsonable_python

from terrascope.analyses.charts import MapImage
from terrascope.services.notices import APPROXIMATE_NOTICE
from terrascope.services.results import AnalysisResult, CommentedResult


def _images(result: AnalysisResult[Any]) -> dict[str, str]:
    return {
        name: chart.figure if isinstance(chart, MapImage) else chart
        for name, chart in result.charts.items()
    }


def _layers(result: AnalysisResult[Any]) -> list[dict[str, Any]]:
    """Describe the overlays, which cover exactly the bounding box of the requested area."""
    return [
        {"title": chart.title, "image": chart.overlay, "legend": to_jsonable_python(chart.legend)}
        for chart in result.charts.values()
        if isinstance(chart, MapImage)
    ]


def report_payload(template: str, result: AnalysisResult[Any]) -> dict[str, Any]:
    """Return the rendered report with its statistics and map layers.

    Args:
        template: File name under ``templates/reports``.
        result: Analysis result, available to the template as ``stats`` and ``charts``;
            ``notice`` holds the caveat about uncalibrated thresholds.
    """
    html = render_template(
        f"reports/{template}",
        stats=result.stats,
        charts=_images(result),
        notice=APPROXIMATE_NOTICE,
    )
    return {
        "report_html": html,
        "stats": to_jsonable_python(result.stats),
        "layers": _layers(result),
    }


def commented_payload(result: CommentedResult[Any]) -> dict[str, Any]:
    """Return the statistics, images, map layers and commentary for the page to lay out."""
    return {
        "stats": to_jsonable_python(result.stats),
        "charts": _images(result),
        "layers": _layers(result),
        "commentary": result.commentary,
    }
