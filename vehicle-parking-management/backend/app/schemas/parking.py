"""
Parking schemas: entry/exit requests, slot info, session details, tickets.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Parking entry / exit
# ---------------------------------------------------------------------------

class ParkingEntryRequest(BaseModel):
    """Request to register a vehicle entry."""

    registration_number: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="Registration number of the vehicle entering",
    )


class ParkingExitResponse(BaseModel):
    """Details returned after processing a vehicle exit."""

    session_id: UUID
    registration_number: str
    vehicle_type: str
    slot_number: str
    entry_time: datetime
    exit_time: datetime
    duration_hours: float
    fee_amount: float
    fee_currency: str
    payment_status: str

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Parking slots
# ---------------------------------------------------------------------------

class ParkingSlotResponse(BaseModel):
    """Details of a single parking slot."""

    id: UUID
    slot_number: str
    slot_type: str
    floor: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SlotAvailabilitySummary(BaseModel):
    """Summary of parking slot availability."""

    total_car_slots: int
    available_car_slots: int
    occupied_car_slots: int
    total_bike_slots: int
    available_bike_slots: int
    occupied_bike_slots: int
    total_slots: int
    total_available: int
    total_occupied: int


# ---------------------------------------------------------------------------
# Parking sessions
# ---------------------------------------------------------------------------

class ParkingSessionResponse(BaseModel):
    """Details of a parking session."""

    id: UUID
    vehicle_id: UUID
    slot_id: UUID
    registration_number: str
    vehicle_type: str
    slot_number: str
    entry_time: datetime
    exit_time: Optional[datetime]
    fee_amount: Optional[float]
    fee_currency: str
    status: str
    payment_status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Parking tickets
# ---------------------------------------------------------------------------

class ParkingTicketResponse(BaseModel):
    """Parking ticket with QR code data."""

    ticket_number: str
    session_id: UUID
    registration_number: str
    vehicle_type: str
    slot_number: str
    floor: str
    entry_time: datetime
    qr_code_data: str  # base64-encoded PNG

    model_config = ConfigDict(from_attributes=True)


class ParkingEntryResponse(BaseModel):
    """Full response after a successful vehicle entry."""

    session: ParkingSessionResponse
    ticket: ParkingTicketResponse
    message: str = "Vehicle entry recorded successfully."

    model_config = ConfigDict(from_attributes=True)
