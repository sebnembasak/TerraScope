"""Limit on how often one visitor may start an analysis."""

from __future__ import annotations

from flask import Flask, request
from flask_limiter import ApplicationLimit, Limiter
from flask_limiter.util import get_remote_address


def init_rate_limit(app: Flask) -> None:
    """Limit the POST requests of each address to ``RATE_LIMIT``, across all endpoints.

    Counts live in the memory of the process, so the application has to run as a single worker.
    """
    limiter = Limiter(
        key_func=get_remote_address,
        application_limits=[ApplicationLimit(app.config["RATE_LIMIT"], methods=["POST"])],
        storage_uri="memory://",
        headers_enabled=True,
        enabled=bool(app.config["RATE_LIMIT"]),
    )
    limiter.request_filter(lambda: request.method != "POST")
    limiter.init_app(app)
