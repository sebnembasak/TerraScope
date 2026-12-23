"""Static pages."""

from __future__ import annotations

from flask import Blueprint, render_template
from flask.typing import ResponseReturnValue

bp = Blueprint("pages", __name__)


@bp.get("/")
def index() -> ResponseReturnValue:
    return render_template("index.html")


@bp.get("/contact")
def contact() -> ResponseReturnValue:
    return render_template("contact.html")


@bp.get("/education")
def education() -> ResponseReturnValue:
    return render_template("education.html")
