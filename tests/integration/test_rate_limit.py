import pytest

from terrascope.app import create_app


def _client(imagery, **overrides):
    return create_app(overrides, env="testing", imagery=imagery).test_client()


def test_visitor_is_limited_across_endpoints(imagery):
    client = _client(imagery, RATE_LIMIT="2 per minute")
    assert client.post("/ndre_analysis", json={}).status_code == 400
    assert client.post("/plant_stress", json={}).status_code == 400

    response = client.post("/moisture_analysis", json={})

    assert response.status_code == 429
    assert response.get_json()["code"] == "RATE_LIMITED"
    assert int(response.headers["Retry-After"]) > 0


def test_pages_and_health_checks_are_not_limited(imagery):
    client = _client(imagery, RATE_LIMIT="1 per minute")

    for _ in range(3):
        assert client.get("/ndre_analysis").status_code == 200
        assert client.get("/health").status_code == 200


@pytest.mark.parametrize(("proxies", "status"), [(1, 400), (0, 429)])
def test_forwarded_address_counts_only_behind_a_proxy(imagery, proxies, status):
    client = _client(imagery, RATE_LIMIT="1 per minute", PROXY_COUNT=proxies)
    client.post("/ndre_analysis", json={}, headers={"X-Forwarded-For": "203.0.113.1"})

    response = client.post("/ndre_analysis", json={}, headers={"X-Forwarded-For": "203.0.113.2"})

    assert response.status_code == status
