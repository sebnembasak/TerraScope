"""Browser security headers sent with every response."""

from __future__ import annotations

from flask import Flask, Response, request

_CDN = "https://cdnjs.cloudflare.com/ajax/libs"

_CONTENT_SECURITY_POLICY = {
    "default-src": "'self'",
    "script-src": f"'self' {_CDN}/leaflet/ {_CDN}/leaflet.draw/",
    "style-src": f"'self' {_CDN}/leaflet/ {_CDN}/leaflet.draw/ https://fonts.googleapis.com",
    # Fire reports colour their legend with style attributes. Style elements stay blocked.
    "style-src-attr": "'unsafe-inline'",
    "font-src": "https://fonts.gstatic.com",
    "img-src": f"'self' data: {_CDN}/ https://*.tile.openstreetmap.org https://*.tiles.maps.eox.at",
    "object-src": "'none'",
    "base-uri": "'none'",
    "form-action": "'self'",
    "frame-ancestors": "'none'",
}

_HEADERS = {
    "Content-Security-Policy": "; ".join(
        f"{directive} {sources}" for directive, sources in _CONTENT_SECURITY_POLICY.items()
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    # OpenStreetMap refuses tile requests that carry no referrer.
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), geolocation=(self), microphone=()",
}


def _add_headers(response: Response) -> Response:
    for name, value in _HEADERS.items():
        response.headers.setdefault(name, value)
    if request.is_secure:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response


def init_security_headers(app: Flask) -> None:
    """Add the security headers to every response of ``app``."""
    app.after_request(_add_headers)
