"""
Vehicle registration and lookup service.
"""

import math
import time
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.models.vehicle import Vehicle
from app.observability.logging import get_logger
from app.observability.metrics import (
    DB_OPERATION_DURATION_SECONDS,
    REGISTERED_VEHICLES_TOTAL,
)
from app.observability.tracing import get_tracer
from app.repositories.parking_session_repository import ParkingSessionRepository
from app.repositories.vehicle_repository import VehicleRepository
from app.schemas.common import PaginatedResponse
from app.schemas.vehicle import VehicleCreate, VehicleResponse, VehicleUpdate

logger = get_logger(__name__)
tracer = get_tracer(__name__)


class VehicleService:
    """Handles vehicle registration, search, updates, and metrics sync."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = VehicleRepository(db)

    def _sync_vehicle_metrics(self) -> None:
        """Update registered vehicle gauge metrics by vehicle type."""
        for v_type in ("car", "bike"):
            count = self.repo.count_by_type(v_type)
            REGISTERED_VEHICLES_TOTAL.labels(vehicle_type=v_type).set(count)

    def register_vehicle(self, data: VehicleCreate) -> Vehicle:
        """Register a new car or bike if its registration number is unique."""
        with tracer.start_as_current_span("vehicle.register") as span:
            span.set_attribute("vehicle.type", data.vehicle_type)
            normalized_reg = data.registration_number.strip().upper()

            existing = self.repo.get_by_registration(normalized_reg)
            if existing:
                raise ConflictException(
                    f"Vehicle with registration '{normalized_reg}' is already registered."
                )

            vehicle = Vehicle(
                registration_number=normalized_reg,
                vehicle_type=data.vehicle_type,
                owner_name=data.owner_name.strip(),
                owner_phone=data.owner_phone.strip(),
                owner_email=data.owner_email.strip() if data.owner_email else None,
            )

            t0 = time.perf_counter()
            created = self.repo.create(vehicle)
            DB_OPERATION_DURATION_SECONDS.labels(operation="vehicle_create").observe(
                time.perf_counter() - t0
            )

            self._sync_vehicle_metrics()
            logger.info(
                "Registered vehicle",
                extra={"vehicle_type": created.vehicle_type},
            )
            return created

    def get_vehicle(self, vehicle_id: UUID) -> Vehicle:
        """Fetch a vehicle by UUID or raise NotFoundException."""
        vehicle = self.repo.get_by_id(vehicle_id)
        if not vehicle:
            raise NotFoundException("Vehicle", str(vehicle_id))
        return vehicle

    def get_vehicle_by_registration(self, reg_number: str) -> Vehicle:
        """Fetch a vehicle by registration number or raise NotFoundException."""
        vehicle = self.repo.get_by_registration(reg_number.strip().upper())
        if not vehicle:
            raise NotFoundException("Vehicle", reg_number)
        return vehicle

    def list_vehicles(
        self,
        page: int = 1,
        page_size: int = 20,
        vehicle_type: Optional[str] = None,
    ) -> PaginatedResponse[VehicleResponse]:
        """List registered vehicles with pagination and optional type filter."""
        with tracer.start_as_current_span("vehicle.list"):
            offset = (page - 1) * page_size
            t0 = time.perf_counter()
            vehicles, total = self.repo.list_vehicles(
                offset=offset, limit=page_size, vehicle_type=vehicle_type
            )
            DB_OPERATION_DURATION_SECONDS.labels(operation="vehicle_list").observe(
                time.perf_counter() - t0
            )
            total_pages = math.ceil(total / page_size) if total > 0 else 0
            return PaginatedResponse[VehicleResponse](
                items=[VehicleResponse.model_validate(v) for v in vehicles],
                total=total,
                page=page,
                page_size=page_size,
                total_pages=total_pages,
            )

    def search_vehicles(
        self, query: str, page: int = 1, page_size: int = 20
    ) -> PaginatedResponse[VehicleResponse]:
        """Search vehicles by registration number or owner name."""
        with tracer.start_as_current_span("vehicle.search"):
            offset = (page - 1) * page_size
            vehicles, total = self.repo.search(
                query_str=query.strip(), offset=offset, limit=page_size
            )
            total_pages = math.ceil(total / page_size) if total > 0 else 0
            return PaginatedResponse[VehicleResponse](
                items=[VehicleResponse.model_validate(v) for v in vehicles],
                total=total,
                page=page,
                page_size=page_size,
                total_pages=total_pages,
            )

    def update_vehicle(self, vehicle_id: UUID, data: VehicleUpdate) -> Vehicle:
        """Update mutable owner contact fields for a vehicle."""
        with tracer.start_as_current_span("vehicle.update"):
            vehicle = self.get_vehicle(vehicle_id)
            if data.owner_name is not None:
                vehicle.owner_name = data.owner_name.strip()
            if data.owner_phone is not None:
                vehicle.owner_phone = data.owner_phone.strip()
            if data.owner_email is not None:
                vehicle.owner_email = data.owner_email.strip()

            updated = self.repo.update(vehicle)
            logger.info(
                "Updated vehicle details",
                extra={"vehicle_type": updated.vehicle_type},
            )
            return updated

    def delete_vehicle(self, vehicle_id: UUID) -> None:
        """Delete a registered vehicle."""
        with tracer.start_as_current_span("vehicle.delete"):
            vehicle = self.get_vehicle(vehicle_id)
            session_repo = ParkingSessionRepository(self.db)
            if session_repo.get_active_by_vehicle(vehicle.id):
                raise ConflictException(
                    "Vehicle is currently parked. Process its exit before deleting it."
                )
            if session_repo.has_any_for_vehicle(vehicle.id):
                # Deleting would also delete its sessions, i.e. fee and payment records.
                raise ConflictException(
                    "Vehicle has parking history and cannot be deleted; "
                    "its sessions hold fee and payment records."
                )
            v_type = vehicle.vehicle_type
            self.repo.delete(vehicle)
            self._sync_vehicle_metrics()
            logger.info("Deleted vehicle", extra={"vehicle_type": v_type})
