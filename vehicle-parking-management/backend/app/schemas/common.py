"""
Common schemas used across the API: pagination, error responses, and
reusable base models.
"""

from datetime import datetime
from typing import Any, Dict, Generic, List, Optional, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ErrorResponse(BaseModel):
    """Standard error response returned by the API."""

    error_code: str
    message: str
    details: Dict[str, Any] = {}
    timestamp: datetime


class PaginationParams(BaseModel):
    """Query parameters for paginated endpoints."""

    page: int = 1
    page_size: int = 20

    @property
    def offset(self) -> int:
        """Calculate the SQL OFFSET from page and page_size."""
        return (self.page - 1) * self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Wrapper for paginated list responses."""

    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class HealthResponse(BaseModel):
    """Response from the /health endpoint."""

    status: str
    service: str
    version: str
    environment: str
    timestamp: datetime


class ReadinessResponse(BaseModel):
    """Response from the /ready endpoint."""

    status: str
    database: str
    timestamp: datetime


class MessageResponse(BaseModel):
    """Generic success message response."""

    message: str

    model_config = ConfigDict(from_attributes=True)
