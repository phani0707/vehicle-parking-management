"""
QR-code-based parking ticket generation service.
"""

import base64
import io
import json
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

import qrcode
from sqlalchemy.orm import Session

from app.models.parking_session import ParkingSession
from app.models.parking_slot import ParkingSlot
from app.models.parking_ticket import ParkingTicket
from app.models.vehicle import Vehicle
from app.observability.logging import get_logger
from app.observability.tracing import get_tracer
from app.repositories.parking_session_repository import ParkingSessionRepository

logger = get_logger(__name__)
tracer = get_tracer(__name__)


class TicketService:
    """Generates and retrieves QR-code parking tickets."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.session_repo = ParkingSessionRepository(db)

    def generate_ticket(
        self,
        session: ParkingSession,
        vehicle: Vehicle,
        slot: ParkingSlot,
    ) -> ParkingTicket:
        """Stage a ParkingTicket with a base64-encoded PNG QR code.

        The ticket is added to the current transaction but not committed; the
        caller commits it together with the session and slot changes.

        The ticket number is derived from the session's UUID rather than a
        running count, so concurrent entries can never produce the same number.
        """
        with tracer.start_as_current_span("ticket.generate") as span:
            date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
            ticket_number = f"TKT-{date_part}-{session.id.hex[:12].upper()}"

            entry_iso = (
                session.entry_time.isoformat()
                if session.entry_time
                else datetime.now(timezone.utc).isoformat()
            )
            qr_payload = json.dumps(
                {
                    "ticket_number": ticket_number,
                    "session_id": str(session.id),
                    "registration_number": vehicle.registration_number,
                    "slot_number": slot.slot_number,
                    "floor": slot.floor,
                    "entry_time": entry_iso,
                }
            )

            qr_image = qrcode.make(qr_payload)
            buffer = io.BytesIO()
            qr_image.save(buffer, format="PNG")
            qr_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")

            ticket = ParkingTicket(
                session_id=session.id,
                ticket_number=ticket_number,
                qr_code_data=qr_base64,
            )
            created = self.session_repo.add_ticket(ticket)
            span.set_attribute("ticket.number", ticket_number)
            logger.info(
                "Generated parking ticket",
                extra={"slot_number": slot.slot_number, "floor": slot.floor},
            )
            return created

    def get_ticket_by_session(self, session_id: UUID) -> Optional[ParkingTicket]:
        """Retrieve a parking ticket by its associated session UUID."""
        return self.session_repo.get_ticket_by_session(session_id)
