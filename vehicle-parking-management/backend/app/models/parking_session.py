"""
ParkingSession ORM model — tracks a single parking visit.

A session starts when a vehicle enters (entry_time is set, status='active')
and ends when it exits (exit_time is set, fee is calculated, status='completed').
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Index, String, Text, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ParkingSession(Base):
    """A parking visit: entry → exit → fee."""

    __tablename__ = "parking_sessions"
    __table_args__ = (
        # A vehicle may have at most one active session at a time. Enforced in the
        # database so concurrent entries for the same vehicle cannot both succeed.
        Index(
            "uq_parking_sessions_active_vehicle",
            "vehicle_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
            sqlite_where=text("status = 'active'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    slot_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("parking_slots.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    entry_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        comment="When the vehicle entered the parking facility",
    )
    exit_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When the vehicle exited (null while still parked)",
    )
    fee_amount: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Calculated parking fee in configured currency",
    )
    fee_currency: Mapped[str] = mapped_column(
        String(5),
        nullable=False,
        default="INR",
        comment="Fee currency code, e.g. INR",
    )
    status: Mapped[str] = mapped_column(
        String(15),
        nullable=False,
        default="active",
        index=True,
        comment="Session status: active or completed",
    )
    payment_status: Mapped[str] = mapped_column(
        String(15),
        nullable=False,
        default="pending",
        comment="Payment status: pending, paid, or failed",
    )
    payment_reference: Mapped[Optional[str]] = mapped_column(
        String(64),
        unique=True,
        nullable=True,
        index=True,
        comment="Unique UPI transaction reference ID",
    )
    upi_qr_data: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Base64-encoded UPI payment QR PNG image",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    vehicle = relationship("Vehicle", back_populates="parking_sessions")
    slot = relationship("ParkingSlot", back_populates="parking_sessions")
    ticket = relationship(
        "ParkingTicket",
        back_populates="session",
        uselist=False,  # one-to-one
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<ParkingSession(id={self.id!r}, status={self.status!r})>"
