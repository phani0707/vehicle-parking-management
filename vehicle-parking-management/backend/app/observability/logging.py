"""
Structured JSON logging with OpenTelemetry trace correlation.

Every log line is a JSON object written to stdout/stderr so that
Fluent Bit (or any container log collector) can parse and forward
it to Elasticsearch, CloudWatch, or any other log backend.

Each log entry includes:
  - timestamp, level, logger, message
  - service name, version, environment
  - trace_id and span_id (from the active OTel span, if any)
  - exception info when applicable

IMPORTANT: Sensitive data (passwords, tokens, PII) must NEVER be logged.
"""

import logging
import sys
from typing import Optional

from opentelemetry import trace
from pythonjsonlogger.json import JsonFormatter

from app.core.config import get_settings


class TraceContextJsonFormatter(JsonFormatter):
    """JSON formatter that injects OpenTelemetry trace context into every log.

    If there is an active span, its trace_id and span_id are added to the
    log record so that logs can be correlated with distributed traces in
    Jaeger / Kibana.
    """

    def __init__(self, *args, **kwargs):
        # Define the fields we always want in the JSON output.
        super().__init__(
            *args,
            fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
            rename_fields={
                "levelname": "level",
                "name": "logger",
                "asctime": "timestamp",
            },
            **kwargs,
        )
        self._settings = get_settings()

    def add_fields(self, log_record, record, message_dict):
        """Add service info and trace context to every log record."""
        super().add_fields(log_record, record, message_dict)

        # Service metadata
        log_record["service"] = self._settings.otel_service_name
        log_record["version"] = self._settings.otel_service_version
        log_record["environment"] = self._settings.otel_environment

        # OpenTelemetry trace context
        span = trace.get_current_span()
        span_context = span.get_span_context()
        if span_context and span_context.is_valid:
            log_record["trace_id"] = format(span_context.trace_id, "032x")
            log_record["span_id"] = format(span_context.span_id, "016x")
        else:
            log_record["trace_id"] = ""
            log_record["span_id"] = ""


def setup_logging(log_level: Optional[str] = None) -> None:
    """Configure the root logger to output structured JSON.

    Call this once at application startup (in main.py lifespan).

    Args:
        log_level: Override log level (e.g. "DEBUG"). Defaults to config.
    """
    settings = get_settings()
    level = getattr(logging, (log_level or settings.log_level).upper(), logging.INFO)

    # Create a stream handler that writes JSON to stdout.
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(TraceContextJsonFormatter())

    # Configure the root logger.
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Remove any existing handlers to avoid duplicate output.
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Suppress noisy library loggers in production.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.DEBUG if settings.debug else logging.WARNING
    )


def get_logger(name: str) -> logging.Logger:
    """Return a named logger.

    Usage:
        from app.observability.logging import get_logger
        logger = get_logger(__name__)
        logger.info("Vehicle entered", extra={"slot": "C-001"})
    """
    return logging.getLogger(name)
