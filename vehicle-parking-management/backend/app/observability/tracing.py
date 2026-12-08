"""
OpenTelemetry distributed tracing setup.

Initializes a TracerProvider with an OTLP exporter so that all
application traces are sent to an OpenTelemetry Collector (which
you configure separately to forward traces to Jaeger).

Auto-instruments:
  - FastAPI incoming HTTP requests
  - SQLAlchemy database operations
  - httpx outgoing HTTP requests

Also provides a convenience function to get a tracer for custom spans.
"""

import logging
from typing import Optional

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
    OTLPSpanExporter as OTLPGrpcSpanExporter,
)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
    OTLPSpanExporter as OTLPHttpSpanExporter,
)
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def _create_exporter(endpoint: str, protocol: str):
    """Create the appropriate OTLP span exporter based on protocol setting."""
    if protocol == "http":
        # For HTTP/protobuf, the endpoint should include /v1/traces
        traces_endpoint = endpoint.rstrip("/")
        if not traces_endpoint.endswith("/v1/traces"):
            traces_endpoint += "/v1/traces"
        return OTLPHttpSpanExporter(endpoint=traces_endpoint)
    # Default to gRPC
    return OTLPGrpcSpanExporter(endpoint=endpoint, insecure=True)


def setup_tracing(fastapi_app=None, engine=None) -> Optional[TracerProvider]:
    """Initialize OpenTelemetry tracing.

    Call this once at application startup.

    Args:
        fastapi_app: The FastAPI application instance (for auto-instrumentation).
        engine: The SQLAlchemy engine (for database span instrumentation).

    Returns:
        The configured TracerProvider, or None if tracing is disabled.
    """
    settings = get_settings()

    if not settings.otel_traces_enabled:
        logger.info("OpenTelemetry tracing is disabled.")
        return None

    # Resource attributes identify this service in traces.
    resource = Resource.create(
        {
            "service.name": settings.otel_service_name,
            "service.version": settings.otel_service_version,
            "deployment.environment": settings.otel_environment,
        }
    )

    # Create the tracer provider.
    provider = TracerProvider(resource=resource)

    # Set up the OTLP exporter.
    try:
        exporter = _create_exporter(
            endpoint=settings.otel_exporter_otlp_endpoint,
            protocol=settings.otel_exporter_otlp_protocol,
        )
        # BatchSpanProcessor batches spans and exports them periodically.
        provider.add_span_processor(BatchSpanProcessor(exporter))
        logger.info(
            "OTLP trace exporter configured",
            extra={
                "endpoint": settings.otel_exporter_otlp_endpoint,
                "protocol": settings.otel_exporter_otlp_protocol,
            },
        )
    except Exception:
        logger.warning(
            "Failed to configure OTLP trace exporter. "
            "Traces will not be exported. The app continues to run.",
            exc_info=True,
        )

    # Register as the global tracer provider.
    trace.set_tracer_provider(provider)

    # --- Auto-instrumentation ---

    # Instrument FastAPI (creates spans for every incoming HTTP request).
    if fastapi_app is not None:
        FastAPIInstrumentor.instrument_app(
            fastapi_app,
            excluded_urls="health,ready,metrics",
        )

    # Instrument SQLAlchemy (creates spans for every database query).
    if engine is not None:
        SQLAlchemyInstrumentor().instrument(engine=engine)

    # Instrument httpx (creates spans for outgoing HTTP requests).
    HTTPXClientInstrumentor().instrument()

    logger.info("OpenTelemetry tracing initialized.")
    return provider


def shutdown_tracing(provider: Optional[TracerProvider]) -> None:
    """Flush and shut down the tracer provider gracefully."""
    if provider is not None:
        provider.shutdown()
        logger.info("OpenTelemetry tracing shut down.")


def get_tracer(name: str) -> trace.Tracer:
    """Get a named tracer for creating custom spans.

    Usage:
        from app.observability.tracing import get_tracer
        tracer = get_tracer(__name__)

        with tracer.start_as_current_span("calculate_fee") as span:
            span.set_attribute("vehicle.type", "car")
            fee = ...
    """
    return trace.get_tracer(name)
