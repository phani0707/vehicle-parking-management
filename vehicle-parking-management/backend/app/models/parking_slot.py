"""
ParkingSlot ORM model — represents a physical parking space.

Slots are pre-created when the application starts (seeded).
  - Floor 1: 100 car slots  (C-001 to C-100)
  - Floor 2: 500 bike slots (B-001 to B-500)

Status transitions:
  available → occupied  (on vehicle entry)
  occupied  → available (on vehicle exit)
  any       → maintenance (manual override)
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ParkingSlot(Base):
    """A physical parking slot in the facility."""

    __tablename__ = "parking_slots"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    slot_number: Mapped[str] = mapped_column(
        String(10),
        unique=True,
        nullable=False,
        index=True,
        comment="Human-readable slot identifier, e.g. C-001 or B-042",
    )
    slot_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        comment="Slot type: car or bike",
    )
    floor: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        comment="Floor identifier: 1 for cars, 2 for bikes",
    )
    status: Mapped[str] = mapped_column(
        String(15),
        nullable=False,
        default="available",
        index=True,
        comment="Slot status: available, occupied, or maintenance",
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

    # Relationship: a slot can have many sessions over time
    parking_sessions = relationship(
        "ParkingSession",
        back_populates="slot",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<ParkingSlot(number={self.slot_number!r}, status={self.status!r})>"
