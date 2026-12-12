"""
ParkingTicket ORM model — a QR-code-based parking ticket.

One ticket is generated per parking session at vehicle entry.
The QR code encodes the ticket_number which can be scanned at exit.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ParkingTicket(Base):
    """A parking ticket with QR code data."""

    __tablename__ = "parking_tickets"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("parking_sessions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        comment="The parking session this ticket belongs to",
    )
    ticket_number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        index=True,
        comment="Human-readable ticket number, e.g. TKT-20261120-3F2A9C1B7D4E",
    )
    qr_code_data: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Base64-encoded QR code PNG image",
    )
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship back to session
    session = relationship("ParkingSession", back_populates="ticket")

    def __repr__(self) -> str:
        return f"<ParkingTicket(number={self.ticket_number!r})>"
