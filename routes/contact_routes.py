from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

bp = Blueprint("contact", __name__)


@bp.get("/contact")
def contact() -> ResponseReturnValue:
    return render_template("contact.html")
