"""Rendering of analysis results into JSON responses."""

from __future__ import annotations

from typing import Any

from flask import jsonify, render_template
from flask.typing import ResponseReturnValue
from pydantic_core import to_jsonable_python

from terrascope.services.notices import APPROXIMATE_NOTICE
from terrascope.services.results import AnalysisResult, CommentedResult


def report_response(template: str, result: AnalysisResult[Any]) -> ResponseReturnValue:
    """Return the rendered report together with its machine-readable statistics.

    Args:
        template: File name under ``templates/reports``.
        result: Analysis result, available to the template as ``stats`` and ``charts``;
            ``notice`` holds the caveat about uncalibrated thresholds.
    """
    html = render_template(
        f"reports/{template}",
        stats=result.stats,
        charts=result.charts,
        notice=APPROXIMATE_NOTICE,
    )
    return jsonify({"report_html": html, "stats": to_jsonable_python(result.stats)})


def commented_response(result: CommentedResult[Any]) -> ResponseReturnValue:
    """Return the statistics, chart images and commentary for the page to lay out."""
    return jsonify(to_jsonable_python(result))
