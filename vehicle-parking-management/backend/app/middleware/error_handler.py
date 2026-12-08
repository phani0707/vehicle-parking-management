"""
Global exception handler middleware.

Converts custom AppExceptions, FastAPI RequestValidationErrors, and unexpected
exceptions into consistent structured JSON responses without leaking internal
stack traces, credentials, or sensitive fields.
"""

from datetime import datetime, timezone

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import AppException
from app.observability.logging import get_logger
from app.observability.metrics import APP_EXCEPTIONS_TOTAL
from app.schemas.common import ErrorResponse

logger = get_logger(__name__)


def _build_error_payload(
    error_code: str,
    message: str,
    details: dict | None = None,
) -> dict:
    """Serialize an ErrorResponse payload with JSON-compatible timestamp."""
    payload = ErrorResponse(
        error_code=error_code,
        message=message,
        details=details or {},
        timestamp=datetime.now(timezone.utc),
    )
    return payload.model_dump(mode="json")


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Handle domain-level AppException errors cleanly."""
    logger.warning(
        "Application error",
        extra={
            "error_code": exc.error_code,
            "status_code": exc.status_code,
            "path": request.url.path,
            "method": request.method,
        },
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=_build_error_payload(
            error_code=exc.error_code,
            message=exc.message,
            details=exc.details,
        ),
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle Pydantic / FastAPI request validation errors with HTTP 422."""
    sanitized_errors = [
        {
            "field": ".".join(str(loc) for loc in err.get("loc", [])),
            "message": err.get("msg", "Invalid value"),
            "type": err.get("type", "validation_error"),
        }
        for err in exc.errors()
    ]
    logger.warning(
        "Request validation failed",
        extra={
            "path": request.url.path,
            "method": request.method,
            "error_count": len(sanitized_errors),
        },
    )
    return JSONResponse(
        status_code=422,
        content=_build_error_payload(
            error_code="VALIDATION_ERROR",
            message="Request validation failed.",
            details={"errors": sanitized_errors},
        ),
    )


async def generic_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Catch-all handler for unexpected server errors (never expose internals)."""
    exc_name = type(exc).__name__
    APP_EXCEPTIONS_TOTAL.labels(exception_type=exc_name).inc()
    logger.error(
        "Unhandled application exception",
        extra={
            "exception_type": exc_name,
            "path": request.url.path,
            "method": request.method,
        },
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content=_build_error_payload(
            error_code="INTERNAL_ERROR",
            message="An unexpected internal error occurred.",
            details={},
        ),
    )
