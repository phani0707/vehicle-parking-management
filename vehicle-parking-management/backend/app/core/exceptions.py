"""
Custom application exceptions.

Each exception maps to a specific HTTP status code and carries a
machine-readable error code plus a human-readable message.
The global error handler middleware converts these into structured
JSON responses.
"""

from typing import Any, Dict, Optional


class AppException(Exception):
    """Base application exception.

    All custom exceptions inherit from this so the global error handler
    can catch them uniformly.
    """

    def __init__(
        self,
        status_code: int = 500,
        error_code: str = "INTERNAL_ERROR",
        message: str = "An unexpected error occurred.",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class NotFoundException(AppException):
    """Resource not found (HTTP 404)."""

    def __init__(
        self,
        resource: str = "Resource",
        resource_id: str = "",
    ) -> None:
        super().__init__(
            status_code=404,
            error_code="NOT_FOUND",
            message=f"{resource} not found.",
            details={"resource": resource, "id": resource_id} if resource_id else {"resource": resource},
        )


class ConflictException(AppException):
    """Resource already exists or conflicts (HTTP 409)."""

    def __init__(self, message: str = "Resource already exists.") -> None:
        super().__init__(
            status_code=409,
            error_code="CONFLICT",
            message=message,
        )


class UnauthorizedException(AppException):
    """Authentication required or failed (HTTP 401)."""

    def __init__(self, message: str = "Authentication required.") -> None:
        super().__init__(
            status_code=401,
            error_code="UNAUTHORIZED",
            message=message,
        )


class ForbiddenException(AppException):
    """Insufficient permissions (HTTP 403)."""

    def __init__(self, message: str = "Insufficient permissions.") -> None:
        super().__init__(
            status_code=403,
            error_code="FORBIDDEN",
            message=message,
        )


class ValidationException(AppException):
    """Request validation failed (HTTP 422)."""

    def __init__(
        self,
        message: str = "Validation failed.",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=422,
            error_code="VALIDATION_ERROR",
            message=message,
            details=details,
        )


class SlotUnavailableException(AppException):
    """No parking slot available for the requested vehicle type (HTTP 409)."""

    def __init__(self, vehicle_type: str = "vehicle") -> None:
        super().__init__(
            status_code=409,
            error_code="SLOT_UNAVAILABLE",
            message=f"No parking slot available for {vehicle_type}.",
            details={"vehicle_type": vehicle_type},
        )


class ParkingSessionException(AppException):
    """Parking session error (HTTP 400)."""

    def __init__(self, message: str = "Parking session error.") -> None:
        super().__init__(
            status_code=400,
            error_code="PARKING_SESSION_ERROR",
            message=message,
        )
