from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

bp = Blueprint("data_analyze", __name__)


@bp.get("/data_analyze")
def data_analyze() -> ResponseReturnValue:
    return render_template("data_analysis.html")
