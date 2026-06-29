"""YOUR self-tests for the toy-service instrumentation."""

import re

from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_metrics_endpoint_returns_200_after_traffic():
    """GET /metrics returns 200 after 3 calls to /echo and 2 calls to /sum."""

    for _ in range(3):
        response = client.post("/echo", json={"message": "hello"})
        assert response.status_code == 200

    for _ in range(2):
        response = client.get("/sum?a=1&b=2")
        assert response.status_code == 200

    response = client.get("/metrics")

    assert response.status_code == 200


def test_metrics_body_contains_three_metric_families():
    """The /metrics body contains requests_total, request_latency_seconds, inflight_requests."""

    response = client.get("/metrics")

    assert "requests_total" in response.text
    assert "request_latency_seconds" in response.text
    assert "inflight_requests" in response.text


def test_echo_counter_has_expected_value():
    """After 3 calls to /echo, requests_total{path="/echo",status="200"} >= 3."""

    for _ in range(3):
        client.post("/echo", json={"message": "hello"})

    response = client.get("/metrics")

    match = re.search(
        r'requests_total\{path="/echo",status="200"\}\s+([0-9.]+)',
        response.text,
    )

    assert match is not None
    assert float(match.group(1)) >= 3


def test_x_request_id_header_set_on_every_non_metrics_response():
    """Every non-/metrics response carries a non-empty X-Request-ID header."""

    echo_response = client.post("/echo", json={"message": "hello"})
    sum_response = client.get("/sum?a=3&b=4")

    assert "X-Request-ID" in echo_response.headers
    assert echo_response.headers["X-Request-ID"] != ""

    assert "X-Request-ID" in sum_response.headers
    assert sum_response.headers["X-Request-ID"] != ""