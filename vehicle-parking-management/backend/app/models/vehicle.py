"""
Vehicle ORM model — represents a registered vehicle (car or bike).

The registration_number is unique and serves as the primary
business identifier shown to parking operators.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Vehicle(Base):
    """A registered vehicle in the parking system."""

    __tablename__ = "vehicles"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    registration_number: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
        index=True,
        comment="Vehicle registration / license plate number",
    )
    vehicle_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        comment="Vehicle type: car or bike",
    )
    owner_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Vehicle owner full name",
    )
    owner_phone: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Owner phone number",
    )
    owner_email: Mapped[str] = mapped_column(
        String(255),
        nullable=True,
        comment="Owner email (optional)",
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

    # Relationship: a vehicle can have many parking sessions
    parking_sessions = relationship(
        "ParkingSession",
        back_populates="vehicle",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Vehicle(reg={self.registration_number!r}, type={self.vehicle_type!r})>"
