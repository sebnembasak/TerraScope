"""Rendering of analysis results into JSON responses."""

from __future__ import annotations

from typing import Any

from flask import jsonify, render_template
from flask.typing import ResponseReturnValue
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


def report_response(template: str, result: AnalysisResult[Any]) -> ResponseReturnValue:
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
    return jsonify(
        {
            "report_html": html,
            "stats": to_jsonable_python(result.stats),
            "layers": _layers(result),
        }
    )


def commented_response(result: CommentedResult[Any]) -> ResponseReturnValue:
    """Return the statistics, images, map layers and commentary for the page to lay out."""
    return jsonify(
        {
            "stats": to_jsonable_python(result.stats),
            "charts": _images(result),
            "layers": _layers(result),
            "commentary": result.commentary,
        }
    )
