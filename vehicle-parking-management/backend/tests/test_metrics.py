"""Prometheus metrics endpoint and structured JSON logging tests."""

import json
import logging

from app.observability.logging import TraceContextJsonFormatter


def test_metrics_endpoint(client):
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "text/plain" in resp.headers["content-type"]


def test_metrics_contains_app_uptime_and_slots(client):
    client.get("/health")
    resp = client.get("/metrics")
    body = resp.text
    assert "app_uptime_seconds" in body
    assert "parking_slots_total" in body
    assert "parking_slots_available" in body
    assert "http_requests_total" in body


def test_structured_json_log_formatter():
    formatter = TraceContextJsonFormatter()
    record = logging.LogRecord(
        name="app.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Test structured log",
        args=(),
        exc_info=None,
    )
    formatted = formatter.format(record)
    parsed = json.loads(formatted)
    assert parsed["level"] == "INFO"
    assert parsed["logger"] == "app.test"
    assert parsed["message"] == "Test structured log"
    assert "service" in parsed
    assert "environment" in parsed
    assert "trace_id" in parsed
    assert "span_id" in parsed
