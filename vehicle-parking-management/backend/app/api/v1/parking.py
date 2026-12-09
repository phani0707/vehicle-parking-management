"""
Parking operations routes: entry, exit, slots, sessions, and QR tickets.
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.exceptions import NotFoundException
from app.models.parking_session import ParkingSession
from app.models.parking_ticket import ParkingTicket
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.parking import (
    ParkingEntryRequest,
    ParkingEntryResponse,
    ParkingExitResponse,
    ParkingSessionResponse,
    ParkingSlotResponse,
    ParkingTicketResponse,
    PaymentStatusResponse,
    SlotAvailabilitySummary,
)
from app.services.parking_service import ParkingService
from app.services.payment_service import PaymentService
from app.services.ticket_service import TicketService

router = APIRouter(prefix="/parking", tags=["Parking"])


def _build_session_response(session: ParkingSession) -> ParkingSessionResponse:
    """Convert a loaded ParkingSession ORM model into ParkingSessionResponse."""
    return ParkingSessionResponse(
        id=session.id,
        vehicle_id=session.vehicle_id,
        slot_id=session.slot_id,
        registration_number=session.vehicle.registration_number,
        vehicle_type=session.vehicle.vehicle_type,
        slot_number=session.slot.slot_number,
        entry_time=session.entry_time,
        exit_time=session.exit_time,
        fee_amount=session.fee_amount,
        fee_currency=session.fee_currency,
        status=session.status,
        payment_status=session.payment_status,
        payment_reference=session.payment_reference,
        upi_qr_data=session.upi_qr_data,
        created_at=session.created_at,
    )


def _build_ticket_response(
    ticket: ParkingTicket, session: ParkingSession
) -> ParkingTicketResponse:
    """Convert ParkingTicket + ParkingSession into ParkingTicketResponse."""
    return ParkingTicketResponse(
        ticket_number=ticket.ticket_number,
        session_id=session.id,
        registration_number=session.vehicle.registration_number,
        vehicle_type=session.vehicle.vehicle_type,
        slot_number=session.slot.slot_number,
        floor=session.slot.floor,
        entry_time=session.entry_time,
        qr_code_data=ticket.qr_code_data,
    )


@router.post(
    "/entry",
    response_model=ParkingEntryResponse,
    status_code=status.HTTP_201_CREATED,
)
def vehicle_entry(
    data: ParkingEntryRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ParkingEntryResponse:
    """Record a vehicle entry, allocate an available slot, and issue a QR ticket."""
    session, ticket = ParkingService(db).process_entry(data.registration_number)
    return ParkingEntryResponse(
        session=_build_session_response(session),
        ticket=_build_ticket_response(ticket, session),
    )


@router.post("/exit/{session_id}", response_model=ParkingExitResponse)
def vehicle_exit(
    session_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ParkingExitResponse:
    """Process a vehicle exit, calculate parking fee, generate UPI QR, and release slot."""
    session = ParkingService(db).process_exit(session_id)
    entry_utc = ParkingService._ensure_utc(session.entry_time)
    exit_utc = ParkingService._ensure_utc(session.exit_time)
    duration_hours = round(
        max((exit_utc - entry_utc).total_seconds() / 3600.0, 0.0), 2
    )
    upi_uri = (
        PaymentService(db).build_upi_uri(
            session.payment_reference,
            float(session.fee_amount or 0.0),
            session.fee_currency,
        )
        if session.payment_reference
        else None
    )
    return ParkingExitResponse(
        session_id=session.id,
        registration_number=session.vehicle.registration_number,
        vehicle_type=session.vehicle.vehicle_type,
        slot_number=session.slot.slot_number,
        entry_time=session.entry_time,
        exit_time=session.exit_time,
        duration_hours=duration_hours,
        fee_amount=session.fee_amount or 0.0,
        fee_currency=session.fee_currency,
        payment_status=session.payment_status,
        payment_reference=session.payment_reference,
        upi_uri=upi_uri,
        upi_qr_data=session.upi_qr_data,
    )


@router.post("/exit/{session_id}/confirm-payment", response_model=PaymentStatusResponse)
def confirm_exit_payment(
    session_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> PaymentStatusResponse:
    """Operator fallback to confirm UPI payment for a completed exit session."""
    session = PaymentService(db).confirm_manual_payment(session_id)
    return PaymentStatusResponse(
        session_id=session.id,
        payment_reference=session.payment_reference,
        payment_status=session.payment_status,
        fee_amount=session.fee_amount,
        fee_currency=session.fee_currency,
    )


@router.get("/slots", response_model=SlotAvailabilitySummary)
def get_slot_availability(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> SlotAvailabilitySummary:
    """Get real-time slot availability summary for cars and bikes."""
    return ParkingService(db).get_slot_availability()


@router.get("/slots/all", response_model=List[ParkingSlotResponse])
def list_all_slots(
    slot_type: Optional[str] = Query(default=None, pattern="^(car|bike)$"),
    slot_status: Optional[str] = Query(
        default=None, alias="status", pattern="^(available|occupied|maintenance)$"
    ),
    floor: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[ParkingSlotResponse]:
    """List parking slots with optional type, status, and floor filters."""
    slots = ParkingService(db).get_all_slots(
        slot_type=slot_type, status=slot_status, floor=floor
    )
    return [ParkingSlotResponse.model_validate(s) for s in slots]


@router.get("/sessions", response_model=PaginatedResponse[ParkingSessionResponse])
def list_sessions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    session_status: Optional[str] = Query(
        default=None, alias="status", pattern="^(active|completed)$"
    ),
    vehicle_type: Optional[str] = Query(default=None, pattern="^(car|bike)$"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> PaginatedResponse[ParkingSessionResponse]:
    """List parking sessions with pagination and optional status/type filters."""
    return ParkingService(db).list_sessions(
        page=page,
        page_size=page_size,
        status=session_status,
        vehicle_type=vehicle_type,
    )


@router.get("/sessions/{session_id}", response_model=ParkingSessionResponse)
def get_session(
    session_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ParkingSessionResponse:
    """Get details of a single parking session."""
    session = ParkingService(db).get_session(session_id)
    return _build_session_response(session)


@router.get("/active", response_model=List[ParkingSessionResponse])
def get_active_sessions(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[ParkingSessionResponse]:
    """List all currently active (parked) sessions."""
    sessions = ParkingService(db).get_active_sessions()
    return [_build_session_response(s) for s in sessions]


@router.get("/ticket/{session_id}", response_model=ParkingTicketResponse)
def get_ticket(
    session_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ParkingTicketResponse:
    """Retrieve the QR parking ticket for a session."""
    session = ParkingService(db).get_session(session_id)
    ticket = TicketService(db).get_ticket_by_session(session_id)
    if not ticket:
        raise NotFoundException("Parking ticket", str(session_id))
    return _build_ticket_response(ticket, session)
