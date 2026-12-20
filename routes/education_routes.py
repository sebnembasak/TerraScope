from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

bp = Blueprint("education", __name__)


@bp.get("/education")
def education() -> ResponseReturnValue:
    return render_template("education.html")
