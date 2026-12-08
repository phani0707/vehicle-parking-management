"""
Application metrics: Prometheus-compatible endpoint + OpenTelemetry metrics.

Exposes a /metrics endpoint that Prometheus can scrape.
Also creates custom business metrics for the parking system.

Metric naming conventions follow Prometheus best practices:
  - snake_case names
  - suffix with _total for counters, _seconds for durations
  - meaningful help text
  - low-cardinality labels only (never use vehicle IDs, emails, etc.)
"""

import time
import logging
from typing import Optional

from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Prometheus registry (custom, to avoid conflicts with default collectors)
# ---------------------------------------------------------------------------
REGISTRY = CollectorRegistry(auto_describe=True)

# ---------------------------------------------------------------------------
# HTTP metrics
# ---------------------------------------------------------------------------

HTTP_REQUEST_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests received.",
    labelnames=["method", "endpoint", "status_code"],
    registry=REGISTRY,
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds.",
    labelnames=["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
    registry=REGISTRY,
)

HTTP_ERROR_TOTAL = Counter(
    "http_errors_total",
    "Total number of HTTP error responses (4xx and 5xx).",
    labelnames=["method", "endpoint", "status_code"],
    registry=REGISTRY,
)

ACTIVE_REQUESTS = Gauge(
    "http_active_requests",
    "Number of HTTP requests currently being processed.",
    registry=REGISTRY,
)

# ---------------------------------------------------------------------------
# Database metrics
# ---------------------------------------------------------------------------

DB_OPERATION_DURATION_SECONDS = Histogram(
    "db_operation_duration_seconds",
    "Database operation duration in seconds.",
    labelnames=["operation"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
    registry=REGISTRY,
)

DB_CONNECTION_ERRORS_TOTAL = Counter(
    "db_connection_errors_total",
    "Total number of database connection errors.",
    registry=REGISTRY,
)

# ---------------------------------------------------------------------------
# Application metrics
# ---------------------------------------------------------------------------

APP_UPTIME_SECONDS = Gauge(
    "app_uptime_seconds",
    "Application uptime in seconds.",
    registry=REGISTRY,
)

APP_EXCEPTIONS_TOTAL = Counter(
    "app_exceptions_total",
    "Total number of unhandled application exceptions.",
    labelnames=["exception_type"],
    registry=REGISTRY,
)

# ---------------------------------------------------------------------------
# Business metrics - Parking
# ---------------------------------------------------------------------------

PARKING_SLOTS_AVAILABLE = Gauge(
    "parking_slots_available",
    "Number of currently available parking slots.",
    labelnames=["slot_type", "floor"],
    registry=REGISTRY,
)

PARKING_SLOTS_TOTAL = Gauge(
    "parking_slots_total",
    "Total number of parking slots.",
    labelnames=["slot_type", "floor"],
    registry=REGISTRY,
)

REGISTERED_VEHICLES_TOTAL = Gauge(
    "registered_vehicles_total",
    "Total number of registered vehicles.",
    labelnames=["vehicle_type"],
    registry=REGISTRY,
)

ACTIVE_PARKING_SESSIONS = Gauge(
    "active_parking_sessions",
    "Number of currently active (ongoing) parking sessions.",
    labelnames=["vehicle_type"],
    registry=REGISTRY,
)

VEHICLE_ENTRY_TOTAL = Counter(
    "vehicle_entry_total",
    "Total number of vehicle entries.",
    labelnames=["vehicle_type"],
    registry=REGISTRY,
)

VEHICLE_EXIT_TOTAL = Counter(
    "vehicle_exit_total",
    "Total number of vehicle exits.",
    labelnames=["vehicle_type"],
    registry=REGISTRY,
)

PARKING_FEE_TOTAL = Counter(
    "parking_fee_transactions_total",
    "Total parking fee collected (in configured currency).",
    labelnames=["vehicle_type", "currency"],
    registry=REGISTRY,
)

PARKING_FEE_FAILED_TOTAL = Counter(
    "parking_fee_failed_total",
    "Total number of failed parking fee transactions.",
    labelnames=["vehicle_type"],
    registry=REGISTRY,
)


# ---------------------------------------------------------------------------
# App start time (for uptime calculation)
# ---------------------------------------------------------------------------
_app_start_time: Optional[float] = None


def record_app_start() -> None:
    """Record the application start time for uptime calculation."""
    global _app_start_time
    _app_start_time = time.time()


def _update_uptime() -> None:
    """Update the uptime gauge."""
    if _app_start_time is not None:
        APP_UPTIME_SECONDS.set(time.time() - _app_start_time)


# ---------------------------------------------------------------------------
# OpenTelemetry OTLP metrics export (optional, configurable via env vars)
# ---------------------------------------------------------------------------


def setup_metrics():
    """Initialize OpenTelemetry MeterProvider with OTLP exporter when enabled."""
    settings = get_settings()
    if not settings.otel_metrics_enabled:
        logger.info("OpenTelemetry OTLP metrics export is disabled.")
        return None

    try:
        from opentelemetry import metrics as otel_metrics
        from opentelemetry.sdk.metrics import MeterProvider
        from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
        from opentelemetry.sdk.resources import Resource

        if settings.otel_exporter_otlp_protocol == "http":
            from opentelemetry.exporter.otlp.proto.http.metric_exporter import (
                OTLPMetricExporter as HttpMetricExporter,
            )

            endpoint = settings.otel_exporter_otlp_endpoint.rstrip("/")
            if not endpoint.endswith("/v1/metrics"):
                endpoint += "/v1/metrics"
            exporter = HttpMetricExporter(endpoint=endpoint)
        else:
            from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import (
                OTLPMetricExporter as GrpcMetricExporter,
            )

            exporter = GrpcMetricExporter(
                endpoint=settings.otel_exporter_otlp_endpoint,
                insecure=True,
            )

        resource = Resource.create(
            {
                "service.name": settings.otel_service_name,
                "service.version": settings.otel_service_version,
                "deployment.environment": settings.otel_environment,
            }
        )
        reader = PeriodicExportingMetricReader(
            exporter,
            export_interval_millis=settings.otel_metrics_export_interval_ms,
        )
        provider = MeterProvider(resource=resource, metric_readers=[reader])
        otel_metrics.set_meter_provider(provider)
        logger.info(
            "OTLP metrics exporter configured",
            extra={
                "endpoint": settings.otel_exporter_otlp_endpoint,
                "protocol": settings.otel_exporter_otlp_protocol,
            },
        )
        return provider
    except Exception:
        logger.warning(
            "Failed to initialize OTLP metrics exporter; /metrics scraping remains active.",
            exc_info=True,
        )
        return None


def shutdown_metrics(provider) -> None:
    """Flush and shut down the OpenTelemetry MeterProvider gracefully."""
    if provider is not None:
        provider.shutdown()
        logger.info("OpenTelemetry metrics shut down.")


# ---------------------------------------------------------------------------
# Metrics endpoint handler
# ---------------------------------------------------------------------------


async def metrics_endpoint(request: Request) -> Response:
    """Serve Prometheus-format metrics.

    This is mounted as a route in main.py:
        app.add_route("/metrics", metrics_endpoint)

    Prometheus scrapes this endpoint periodically.
    """
    _update_uptime()
    body = generate_latest(REGISTRY)
    return Response(
        content=body,
        media_type=CONTENT_TYPE_LATEST,
    )
