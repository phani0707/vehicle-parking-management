"""
Core parking business logic service: slot allocation, entry/exit, fee calculation.
"""

import math
import time
from datetime import datetime, timezone
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import (
    NotFoundException,
    ParkingSessionException,
    SlotUnavailableException,
)
from app.models.parking_session import ParkingSession
from app.models.parking_slot import ParkingSlot
from app.models.parking_ticket import ParkingTicket
from app.observability.logging import get_logger
from app.observability.metrics import (
    ACTIVE_PARKING_SESSIONS,
    DB_OPERATION_DURATION_SECONDS,
    PARKING_FEE_FAILED_TOTAL,
    PARKING_FEE_TOTAL,
    PARKING_SLOTS_AVAILABLE,
    PARKING_SLOTS_TOTAL,
    REGISTERED_VEHICLES_TOTAL,
    VEHICLE_ENTRY_TOTAL,
    VEHICLE_EXIT_TOTAL,
)
from app.observability.tracing import get_tracer
from app.repositories.parking_session_repository import ParkingSessionRepository
from app.repositories.parking_slot_repository import ParkingSlotRepository
from app.repositories.vehicle_repository import VehicleRepository
from app.schemas.common import PaginatedResponse
from app.schemas.parking import ParkingSessionResponse, SlotAvailabilitySummary
from app.services.payment_service import PaymentService
from app.services.ticket_service import TicketService

logger = get_logger(__name__)
tracer = get_tracer(__name__)


class ParkingService:
    """Coordinates vehicle entry, exit, slot allocation, fee calculation, and seeding."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.vehicle_repo = VehicleRepository(db)
        self.slot_repo = ParkingSlotRepository(db)
        self.session_repo = ParkingSessionRepository(db)
        self.ticket_service = TicketService(db)
        self.settings = get_settings()

    @staticmethod
    def _ensure_utc(dt: datetime) -> datetime:
        """Attach UTC tzinfo when reading naive datetimes (e.g. from SQLite)."""
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    @staticmethod
    def _to_session_response(session: ParkingSession) -> ParkingSessionResponse:
        """Map a ParkingSession ORM instance to its API response schema."""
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

    def process_entry(
        self, registration_number: str
    ) -> Tuple[ParkingSession, ParkingTicket]:
        """Record vehicle entry, allocate an available slot, and issue a QR ticket."""
        with tracer.start_as_current_span("parking.entry") as span:
            normalized_reg = registration_number.strip().upper()
            vehicle = self.vehicle_repo.get_by_registration(normalized_reg)
            if not vehicle:
                raise NotFoundException("Vehicle", normalized_reg)

            span.set_attribute("vehicle.type", vehicle.vehicle_type)

            active = self.session_repo.get_active_by_vehicle(vehicle.id)
            if active:
                raise ParkingSessionException(
                    "Vehicle already has an active parking session."
                )

            # Everything below runs in one transaction: the slot is locked when it
            # is picked, and slot status, session and ticket are committed together
            # (or rolled back together), so a failure can never strand a slot.
            t0 = time.perf_counter()
            try:
                slot = self.slot_repo.find_available(vehicle.vehicle_type, lock=True)
                if not slot:
                    PARKING_FEE_FAILED_TOTAL.labels(
                        vehicle_type=vehicle.vehicle_type
                    ).inc()
                    raise SlotUnavailableException(vehicle.vehicle_type)

                span.set_attribute("slot.number", slot.slot_number)
                span.set_attribute("slot.floor", slot.floor)

                slot.status = "occupied"
                session = ParkingSession(
                    vehicle_id=vehicle.id,
                    slot_id=slot.id,
                    entry_time=datetime.now(timezone.utc),
                    fee_currency=self.settings.fee_currency,
                    status="active",
                    payment_status="pending",
                )
                self.db.add(session)
                self.db.flush()  # assigns session.id, needed for the ticket
                ticket = self.ticket_service.generate_ticket(session, vehicle, slot)
                self.db.commit()
            except IntegrityError as exc:
                # The unique "one active session per vehicle" index caught a
                # concurrent entry for the same vehicle.
                self.db.rollback()
                raise ParkingSessionException(
                    "Vehicle already has an active parking session."
                ) from exc
            except Exception:
                self.db.rollback()
                raise
            DB_OPERATION_DURATION_SECONDS.labels(operation="parking_entry").observe(
                time.perf_counter() - t0
            )
            created_session = session

            # Refresh relationships for response serialization
            loaded_session = self.session_repo.get_by_id(created_session.id) or created_session

            VEHICLE_ENTRY_TOTAL.labels(vehicle_type=vehicle.vehicle_type).inc()
            self.update_metrics_gauges()

            logger.info(
                "Vehicle entered parking facility",
                extra={
                    "vehicle_type": vehicle.vehicle_type,
                    "slot_number": slot.slot_number,
                    "floor": slot.floor,
                },
            )
            return loaded_session, ticket

    def process_exit(self, session_id: UUID) -> ParkingSession:
        """Complete a parking session, calculate fee, and free the parking slot."""
        with tracer.start_as_current_span("parking.exit") as span:
            # Lock the session row so two concurrent exits cannot both bill it;
            # session completion and slot release are committed together.
            t0 = time.perf_counter()
            try:
                session = self.session_repo.get_by_id(session_id, lock=True)
                if not session:
                    raise NotFoundException("Parking session", str(session_id))

                if session.status != "active":
                    raise ParkingSessionException(
                        "Parking session is already completed."
                    )

                vehicle_type = session.vehicle.vehicle_type
                span.set_attribute("vehicle.type", vehicle_type)
                span.set_attribute("slot.number", session.slot.slot_number)

                exit_time = datetime.now(timezone.utc)
                try:
                    fee = self._calculate_fee(
                        session.entry_time, exit_time, vehicle_type
                    )
                except Exception:
                    PARKING_FEE_FAILED_TOTAL.labels(vehicle_type=vehicle_type).inc()
                    raise

                session.exit_time = exit_time
                session.fee_amount = fee
                session.status = "completed"
                session.payment_status = "pending"
                PaymentService(self.db).create_upi_payment_qr(session)
                session.slot.status = "available"
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise
            self.db.refresh(session)
            updated_session = session
            DB_OPERATION_DURATION_SECONDS.labels(operation="parking_exit").observe(
                time.perf_counter() - t0
            )

            VEHICLE_EXIT_TOTAL.labels(vehicle_type=vehicle_type).inc()
            self.update_metrics_gauges()

            logger.info(
                "Vehicle exited parking facility",
                extra={
                    "vehicle_type": vehicle_type,
                    "slot_number": session.slot.slot_number,
                    "fee_amount": fee,
                    "currency": session.fee_currency,
                },
            )
            return updated_session

    def _calculate_fee(
        self, entry_time: datetime, exit_time: datetime, vehicle_type: str
    ) -> float:
        """Compute parking fee rounded up to whole hours (minimum 1 hour)."""
        with tracer.start_as_current_span("parking.calculate_fee") as span:
            entry_utc = self._ensure_utc(entry_time)
            exit_utc = self._ensure_utc(exit_time)
            raw_hours = max((exit_utc - entry_utc).total_seconds() / 3600.0, 0.0)
            billable_hours = max(1, math.ceil(raw_hours))

            rate = (
                self.settings.car_hourly_rate
                if vehicle_type == "car"
                else self.settings.bike_hourly_rate
            )
            fee = round(billable_hours * rate, 2)

            span.set_attribute("parking.duration_hours", round(raw_hours, 4))
            span.set_attribute("parking.billable_hours", billable_hours)
            span.set_attribute("parking.fee", fee)
            span.set_attribute("vehicle.type", vehicle_type)
            return fee

    def get_slot_availability(self) -> SlotAvailabilitySummary:
        """Return live slot availability counts for cars, bikes, and overall."""
        total_car = self.slot_repo.count_total("car")
        avail_car = self.slot_repo.count_available("car")
        occ_car = self.slot_repo.count_occupied("car")

        total_bike = self.slot_repo.count_total("bike")
        avail_bike = self.slot_repo.count_available("bike")
        occ_bike = self.slot_repo.count_occupied("bike")

        return SlotAvailabilitySummary(
            total_car_slots=total_car,
            available_car_slots=avail_car,
            occupied_car_slots=occ_car,
            total_bike_slots=total_bike,
            available_bike_slots=avail_bike,
            occupied_bike_slots=occ_bike,
            total_slots=total_car + total_bike,
            total_available=avail_car + avail_bike,
            total_occupied=occ_car + occ_bike,
        )

    def get_all_slots(
        self,
        slot_type: Optional[str] = None,
        status: Optional[str] = None,
        floor: Optional[str] = None,
    ) -> List[ParkingSlot]:
        """List parking slots with optional filtering."""
        return self.slot_repo.list_all(
            slot_type=slot_type, status=status, floor=floor
        )

    def get_session(self, session_id: UUID) -> ParkingSession:
        """Fetch a single parking session or raise NotFoundException."""
        session = self.session_repo.get_by_id(session_id)
        if not session:
            raise NotFoundException("Parking session", str(session_id))
        return session

    def list_sessions(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        vehicle_type: Optional[str] = None,
    ) -> PaginatedResponse[ParkingSessionResponse]:
        """List paginated parking sessions with optional filters."""
        offset = (page - 1) * page_size
        sessions, total = self.session_repo.list_sessions(
            offset=offset, limit=page_size, status=status, vehicle_type=vehicle_type
        )
        total_pages = math.ceil(total / page_size) if total > 0 else 0
        return PaginatedResponse[ParkingSessionResponse](
            items=[self._to_session_response(s) for s in sessions],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_active_sessions(self) -> List[ParkingSession]:
        """Return all currently ongoing parking sessions."""
        return self.session_repo.get_active_sessions()

    def seed_parking_slots(self) -> None:
        """Seed Floor 1 car slots (C-001..C-100) and Floor 2 bike slots (B-001..B-500)."""
        if self.slot_repo.exists_any():
            return

        slots: List[ParkingSlot] = []
        for idx in range(1, self.settings.total_car_slots + 1):
            slots.append(
                ParkingSlot(
                    slot_number=f"C-{idx:03d}",
                    slot_type="car",
                    floor="1",
                    status="available",
                )
            )
        for idx in range(1, self.settings.total_bike_slots + 1):
            slots.append(
                ParkingSlot(
                    slot_number=f"B-{idx:03d}",
                    slot_type="bike",
                    floor="2",
                    status="available",
                )
            )

        self.slot_repo.bulk_create(slots)
        self.update_metrics_gauges()
        logger.info(
            "Seeded parking slots",
            extra={
                "car_slots": self.settings.total_car_slots,
                "bike_slots": self.settings.total_bike_slots,
            },
        )

    def update_metrics_gauges(self) -> None:
        """Synchronize Prometheus gauges with current database state."""
        for slot_type, floor in (("car", "1"), ("bike", "2")):
            PARKING_SLOTS_AVAILABLE.labels(slot_type=slot_type, floor=floor).set(
                self.slot_repo.count_available(slot_type)
            )
            PARKING_SLOTS_TOTAL.labels(slot_type=slot_type, floor=floor).set(
                self.slot_repo.count_total(slot_type)
            )
            ACTIVE_PARKING_SESSIONS.labels(vehicle_type=slot_type).set(
                self.session_repo.count_active(slot_type)
            )
            REGISTERED_VEHICLES_TOTAL.labels(vehicle_type=slot_type).set(
                self.vehicle_repo.count_by_type(slot_type)
            )
