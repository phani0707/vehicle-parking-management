"""
Parking slot repository: database operations for parking slots.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.parking_slot import ParkingSlot


class ParkingSlotRepository:
    """Data access for the parking_slots table."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, slot_id: UUID) -> Optional[ParkingSlot]:
        """Find a slot by UUID."""
        return self.db.query(ParkingSlot).filter(ParkingSlot.id == slot_id).first()

    def get_by_number(self, slot_number: str) -> Optional[ParkingSlot]:
        """Find a slot by its human-readable number (e.g. 'C-042')."""
        return (
            self.db.query(ParkingSlot)
            .filter(ParkingSlot.slot_number == slot_number)
            .first()
        )

    def find_available(self, slot_type: str, lock: bool = False) -> Optional[ParkingSlot]:
        """Find the first available slot for a given vehicle type.

        Returns the slot with the lowest number to keep allocation predictable.
        With ``lock=True`` the row is locked (``FOR UPDATE SKIP LOCKED``) until the
        caller's transaction ends, so concurrent entries never receive the same
        slot; rows already locked by another transaction are skipped. Databases
        without row locking (SQLite) ignore the clause.
        """
        query = (
            self.db.query(ParkingSlot)
            .filter(
                ParkingSlot.slot_type == slot_type,
                ParkingSlot.status == "available",
            )
            .order_by(ParkingSlot.slot_number)
        )
        if lock:
            query = query.with_for_update(skip_locked=True)
        return query.first()

    def count_available(self, slot_type: str) -> int:
        """Count available slots for a given type."""
        return (
            self.db.query(func.count(ParkingSlot.id))
            .filter(
                ParkingSlot.slot_type == slot_type,
                ParkingSlot.status == "available",
            )
            .scalar()
        )

    def count_occupied(self, slot_type: str) -> int:
        """Count occupied slots for a given type."""
        return (
            self.db.query(func.count(ParkingSlot.id))
            .filter(
                ParkingSlot.slot_type == slot_type,
                ParkingSlot.status == "occupied",
            )
            .scalar()
        )

    def count_total(self, slot_type: str) -> int:
        """Count total slots for a given type."""
        return (
            self.db.query(func.count(ParkingSlot.id))
            .filter(ParkingSlot.slot_type == slot_type)
            .scalar()
        )

    def list_all(
        self,
        slot_type: Optional[str] = None,
        status: Optional[str] = None,
        floor: Optional[str] = None,
    ) -> List[ParkingSlot]:
        """List slots with optional filters."""
        query = self.db.query(ParkingSlot)
        if slot_type:
            query = query.filter(ParkingSlot.slot_type == slot_type)
        if status:
            query = query.filter(ParkingSlot.status == status)
        if floor:
            query = query.filter(ParkingSlot.floor == floor)
        return query.order_by(ParkingSlot.slot_number).all()

    def update_status(self, slot: ParkingSlot, new_status: str) -> ParkingSlot:
        """Change a slot's status (available, occupied, maintenance)."""
        slot.status = new_status
        self.db.commit()
        self.db.refresh(slot)
        return slot

    def create(self, slot: ParkingSlot) -> ParkingSlot:
        """Insert a new parking slot."""
        self.db.add(slot)
        self.db.commit()
        self.db.refresh(slot)
        return slot

    def bulk_create(self, slots: List[ParkingSlot]) -> None:
        """Insert many slots at once (used for initial seeding)."""
        self.db.add_all(slots)
        self.db.commit()

    def exists_any(self) -> bool:
        """Check whether any slots exist (for seed detection)."""
        return self.db.query(ParkingSlot.id).first() is not None
