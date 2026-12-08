"""
Vehicle repository: database operations for registered vehicles.
"""

from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.vehicle import Vehicle


class VehicleRepository:
    """Data access for the vehicles table."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, vehicle_id: UUID) -> Optional[Vehicle]:
        """Find a vehicle by UUID."""
        return self.db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()

    def get_by_registration(self, registration_number: str) -> Optional[Vehicle]:
        """Find a vehicle by its registration number."""
        return (
            self.db.query(Vehicle)
            .filter(Vehicle.registration_number == registration_number.upper())
            .first()
        )

    def list_vehicles(
        self,
        offset: int = 0,
        limit: int = 20,
        vehicle_type: Optional[str] = None,
    ) -> Tuple[List[Vehicle], int]:
        """Return a paginated list of vehicles and the total count.

        Args:
            offset: Number of rows to skip.
            limit: Max rows to return.
            vehicle_type: Optional filter by 'car' or 'bike'.

        Returns:
            Tuple of (vehicles_list, total_count).
        """
        query = self.db.query(Vehicle)
        if vehicle_type:
            query = query.filter(Vehicle.vehicle_type == vehicle_type)

        total = query.count()
        vehicles = (
            query.order_by(Vehicle.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return vehicles, total

    def search(
        self,
        query_str: str,
        offset: int = 0,
        limit: int = 20,
    ) -> Tuple[List[Vehicle], int]:
        """Search vehicles by registration number or owner name.

        Uses case-insensitive LIKE matching.
        """
        pattern = f"%{query_str}%"
        query = self.db.query(Vehicle).filter(
            or_(
                Vehicle.registration_number.ilike(pattern),
                Vehicle.owner_name.ilike(pattern),
            )
        )
        total = query.count()
        vehicles = query.order_by(Vehicle.created_at.desc()).offset(offset).limit(limit).all()
        return vehicles, total

    def create(self, vehicle: Vehicle) -> Vehicle:
        """Insert a new vehicle."""
        # Normalize registration number to uppercase
        vehicle.registration_number = vehicle.registration_number.upper()
        self.db.add(vehicle)
        self.db.commit()
        self.db.refresh(vehicle)
        return vehicle

    def update(self, vehicle: Vehicle) -> Vehicle:
        """Persist changes to an existing vehicle."""
        self.db.commit()
        self.db.refresh(vehicle)
        return vehicle

    def delete(self, vehicle: Vehicle) -> None:
        """Remove a vehicle record."""
        self.db.delete(vehicle)
        self.db.commit()

    def count_by_type(self, vehicle_type: str) -> int:
        """Count vehicles of a given type."""
        return (
            self.db.query(func.count(Vehicle.id))
            .filter(Vehicle.vehicle_type == vehicle_type)
            .scalar()
        )

    def total_count(self) -> int:
        """Count all registered vehicles."""
        return self.db.query(func.count(Vehicle.id)).scalar()
