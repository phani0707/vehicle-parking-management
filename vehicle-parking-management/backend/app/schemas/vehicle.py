"""
Vehicle schemas: registration, update, and response models.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class VehicleCreate(BaseModel):
    """Schema for registering a new vehicle."""

    registration_number: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="Unique vehicle registration / license plate number",
    )
    vehicle_type: str = Field(
        ...,
        pattern="^(car|bike)$",
        description="Vehicle type: 'car' or 'bike'",
    )
    owner_name: str = Field(..., min_length=1, max_length=100)
    owner_phone: str = Field(..., min_length=5, max_length=20)
    owner_email: Optional[str] = Field(None, max_length=255)


class VehicleUpdate(BaseModel):
    """Schema for updating vehicle details (partial update)."""

    owner_name: Optional[str] = Field(None, min_length=1, max_length=100)
    owner_phone: Optional[str] = Field(None, min_length=5, max_length=20)
    owner_email: Optional[str] = Field(None, max_length=255)


class VehicleResponse(BaseModel):
    """Vehicle details returned by the API."""

    id: UUID
    registration_number: str
    vehicle_type: str
    owner_name: str
    owner_phone: str
    owner_email: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
