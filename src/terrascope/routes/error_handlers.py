"""Translate exceptions into consistent JSON error responses.

Error bodies always have the shape ``{"error": <message>, "code": <code>}`` and may carry
``details``. Stack traces are only written to the log, never to the client.
"""

from __future__ import annotations

import logging
from typing import Any

from flask import Flask, Response, jsonify, request
from flask.typing import ResponseReturnValue
from flask_limiter import RateLimitExceeded
from oauthlib.oauth2 import OAuth2Error
from pydantic import ValidationError
from pydantic_core import ErrorDetails
from sentinelhub.exceptions import DownloadFailedException
from werkzeug.exceptions import HTTPException

from terrascope.utils.errors import (
    AccountRefusedError,
    CredentialsRejectedError,
    InvalidRequestError,
    RateLimitError,
    TerraScopeError,
    UpstreamServiceError,
)

logger = logging.getLogger(__name__)

_HTTP_MESSAGES: dict[int, str] = {
    400: "Geçersiz istek.",
    404: "İstenen kaynak bulunamadı.",
    405: "Bu HTTP yöntemi desteklenmiyor.",
    413: "İstek gövdesi çok büyük.",
    415: "İstek JSON formatında olmalıdır.",
}

# The provider accepted the credentials but not the request: expired account or no units left.
_REFUSED_STATUSES = frozenset({401, 402, 403})

_PYDANTIC_MESSAGES: dict[str, str] = {
    "missing": "zorunlu alan eksik",
    "date_type": "geçerli bir tarih olmalı (YYYY-AA-GG)",
    "date_parsing": "geçerli bir tarih olmalı (YYYY-AA-GG)",
    "date_from_datetime_parsing": "geçerli bir tarih olmalı (YYYY-AA-GG)",
    "float_parsing": "sayısal bir değer olmalı",
    "float_type": "sayısal bir değer olmalı",
    "tuple_type": "4 sayıdan oluşan bir liste olmalı",
    "too_short": "4 değer içermeli: [min_lon, min_lat, max_lon, max_lat]",
    "too_long": "4 değer içermeli: [min_lon, min_lat, max_lon, max_lat]",
    "greater_than": "izin verilen aralığın dışında",
    "less_than_equal": "izin verilen aralığın dışında",
    "string_too_short": "boş olamaz",
    "string_too_long": "çok uzun",
}


def _describe(error: ErrorDetails) -> dict[str, str]:
    field = ".".join(str(part) for part in error["loc"] if not isinstance(part, int))
    error_type = error["type"]
    if error_type == "value_error":
        message = str(error.get("ctx", {}).get("error", error["msg"]))
    elif error_type == "literal_error":
        message = f"şu değerlerden biri olmalı: {error.get('ctx', {}).get('expected', '')}"
    else:
        message = _PYDANTIC_MESSAGES.get(error_type, error["msg"])
    return {"field": field, "message": message}


def _json_error(
    error: TerraScopeError, details: list[dict[str, str]] | None = None
) -> tuple[Response, int]:
    body: dict[str, Any] = error.to_dict()
    if details:
        body["details"] = details
    return jsonify(body), error.status_code


def _handle_domain_error(error: TerraScopeError) -> tuple[Response, int]:
    log = logger.error if error.status_code >= 500 else logger.info
    log("%s %s -> %s: %s", request.method, request.path, error.code, error.message)
    return _json_error(error)


def _handle_validation_error(error: ValidationError) -> tuple[Response, int]:
    details: list[dict[str, str]] = []
    for item in error.errors():
        described = _describe(item)
        if described not in details:
            details.append(described)
    summary = "; ".join(
        f"{item['field']}: {item['message']}" if item["field"] else item["message"]
        for item in details
    )
    logger.info("%s %s -> invalid payload: %s", request.method, request.path, summary)
    return _json_error(InvalidRequestError(f"Geçersiz istek — {summary}."), details)


def _handle_upstream_error(error: DownloadFailedException) -> tuple[Response, int]:
    logger.error("Sentinel Hub request failed: %s", error)
    response = getattr(error.request_exception, "response", None)
    if response is not None and response.status_code in _REFUSED_STATUSES:
        return _json_error(AccountRefusedError())
    return _json_error(UpstreamServiceError())


def _handle_rejected_credentials(error: OAuth2Error) -> tuple[Response, int]:
    logger.info("Sentinel Hub rejected the credentials: %s", error.error)
    return _json_error(CredentialsRejectedError())


def _handle_rate_limit(_: RateLimitExceeded) -> tuple[Response, int]:
    return _handle_domain_error(RateLimitError())


def _handle_http_error(error: HTTPException) -> ResponseReturnValue:
    if request.method == "GET" and not request.is_json:
        return error.get_response()
    status = error.code or 500
    message = _HTTP_MESSAGES.get(status, error.description or "İstek işlenemedi.")
    return jsonify({"error": message, "code": f"HTTP_{status}"}), status


def _handle_unexpected_error(error: Exception) -> tuple[Response, int]:
    logger.exception("Unhandled error on %s %s", request.method, request.path)
    return _json_error(TerraScopeError())


def register_error_handlers(app: Flask) -> None:
    """Attach the JSON error handlers to ``app``."""
    app.register_error_handler(TerraScopeError, _handle_domain_error)
    app.register_error_handler(ValidationError, _handle_validation_error)
    app.register_error_handler(DownloadFailedException, _handle_upstream_error)
    app.register_error_handler(OAuth2Error, _handle_rejected_credentials)
    app.register_error_handler(RateLimitExceeded, _handle_rate_limit)
    app.register_error_handler(HTTPException, _handle_http_error)
    app.register_error_handler(Exception, _handle_unexpected_error)
