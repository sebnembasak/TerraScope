import re

import pytest

VALID_BODY = (
    '{"bbox": [32.45, 37.85, 32.50, 37.89], "start_date": "2025-06-01", "end_date": "2025-06-30"}'
)
PAGES = [
    "/",
    "/education",
    "/api-key",
    "/ndre_analysis",
    "/plant_stress",
    "/fire_analysis",
]


@pytest.mark.parametrize("path", [*PAGES, "/health", "/no-such-page"])
def test_every_response_carries_the_headers(client, path):
    headers = client.get(path).headers

    assert "script-src 'self'" in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert "Strict-Transport-Security" not in headers


def test_policy_allows_the_tiles_of_both_base_maps(client):
    policy = client.get("/ndre_analysis").headers["Content-Security-Policy"]
    images = next(rule for rule in policy.split("; ") if rule.startswith("img-src"))

    assert "https://*.tile.openstreetmap.org" in images
    assert "https://*.tiles.maps.eox.at" in images


def test_https_responses_require_https_afterwards(client):
    headers = client.get("/health", base_url="https://localhost").headers

    assert headers["Strict-Transport-Security"].startswith("max-age=")


def test_pages_have_no_inline_code_the_policy_would_block(client):
    pages = [
        rule.rule
        for rule in client.application.url_map.iter_rules()
        if "GET" in rule.methods and not rule.arguments
    ]
    assert set(PAGES) <= set(pages)

    for path in pages:
        html = client.get(path).get_data(as_text=True)
        assert not re.search(r"<script(?![^>]*\ssrc=)|<style|\son\w+\s*=\s*\"", html), path


@pytest.mark.parametrize(
    "content_type", ["text/plain", "application/x-www-form-urlencoded", "multipart/form-data"]
)
def test_bodies_another_site_could_post_are_refused(client, content_type):
    # Browsers send these types across origins without asking. JSON needs a CORS preflight.
    response = client.post("/ndre_analysis", data=VALID_BODY, content_type=content_type)

    assert response.status_code == 400


def test_other_origins_get_no_cors_permission(client):
    response = client.options(
        "/ndre_analysis",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert "Access-Control-Allow-Origin" not in response.headers
