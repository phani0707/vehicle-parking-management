"""
Integration tests for OpenTelemetry W3C trace propagation, log correlation,
and end-to-end Prometheus business metrics updates.
"""

import json
import logging

from opentelemetry import propagate
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from app.observability.logging import TraceContextJsonFormatter


def test_w3c_traceparent_propagation_and_log_correlation():
    """Verify W3C traceparent extraction correlates trace_id and span_id in JSON logs."""
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("test.integration")

    incoming_trace_id = "4bf92f3577b34da6a3ce929d0e0e4736"
    parent_span_id = "00f067aa0ba902b7"
    carrier = {"traceparent": f"00-{incoming_trace_id}-{parent_span_id}-01"}

    ctx = propagate.extract(carrier)
    formatter = TraceContextJsonFormatter()

    with tracer.start_as_current_span("http.request", context=ctx) as span:
        span_ctx = span.get_span_context()
        expected_span_id = format(span_ctx.span_id, "016x")

        record = logging.LogRecord(
            name="app.integration",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="Processed traced parking operation",
            args=(),
            exc_info=None,
        )
        payload = json.loads(formatter.format(record))

    assert payload["trace_id"] == incoming_trace_id
    assert payload["span_id"] == expected_span_id
    assert payload["level"] == "INFO"
    assert payload["message"] == "Processed traced parking operation"

    spans = exporter.get_finished_spans()
    assert len(spans) == 1
    assert format(spans[0].context.trace_id, "032x") == incoming_trace_id
    provider.shutdown()


def test_cors_allows_frontend_origin(client):
    """Verify CORS preflight allows configured React frontend origin."""
    resp = client.options(
        "/api/v1/vehicles/",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization,traceparent",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_end_to_end_parking_updates_prometheus_metrics(client, auth_headers):
    """Verify entry -> exit -> report flow updates business metrics in /metrics."""
    reg = client.post(
        "/api/v1/vehicles/",
        headers=auth_headers,
        json={
            "registration_number": "KA09ZZ1111",
            "vehicle_type": "bike",
            "owner_name": "Integration Rider",
            "owner_phone": "9888877777",
        },
    )
    assert reg.status_code == 201

    entry = client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": "KA09ZZ1111"},
    )
    assert entry.status_code == 201
    session_id = entry.json()["session"]["id"]

    exit_resp = client.post(
        f"/api/v1/parking/exit/{session_id}",
        headers=auth_headers,
    )
    assert exit_resp.status_code == 200
    assert exit_resp.json()["fee_amount"] == 30.0
    assert exit_resp.json()["fee_currency"] == "INR"

    confirm_resp = client.post(
        f"/api/v1/parking/exit/{session_id}/confirm-payment",
        headers=auth_headers,
    )
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["payment_status"] == "paid"

    metrics_resp = client.get("/metrics")
    assert metrics_resp.status_code == 200
    body = metrics_resp.text
    assert 'vehicle_entry_total{vehicle_type="bike"}' in body
    assert 'vehicle_exit_total{vehicle_type="bike"}' in body
    assert 'parking_fee_transactions_total{currency="INR",vehicle_type="bike"}' in body
    assert 'parking_slots_available{floor="2",slot_type="bike"} 500.0' in body
