"""
ParkingSession repository: database operations for parking sessions and tickets.
"""

from datetime import date, datetime, time, timezone
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.parking_session import ParkingSession
from app.models.parking_slot import ParkingSlot
from app.models.parking_ticket import ParkingTicket
from app.models.vehicle import Vehicle


class ParkingSessionRepository:
    """Data access for the parking_sessions and parking_tickets tables."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(
        self, session_id: UUID, lock: bool = False
    ) -> Optional[ParkingSession]:
        """Find a parking session by UUID with vehicle, slot, and ticket loaded.

        With ``lock=True`` the session row is locked (``FOR UPDATE``) until the
        caller's transaction ends, so two concurrent exits cannot both process it.
        """
        query = (
            self.db.query(ParkingSession)
            .options(
                joinedload(ParkingSession.vehicle),
                joinedload(ParkingSession.slot),
                joinedload(ParkingSession.ticket),
            )
            .filter(ParkingSession.id == session_id)
        )
        if lock:
            query = query.with_for_update(of=ParkingSession)
        return query.first()

    def has_any_for_vehicle(self, vehicle_id: UUID) -> bool:
        """Return True if the vehicle has any parking session (active or completed)."""
        return (
            self.db.query(ParkingSession.id)
            .filter(ParkingSession.vehicle_id == vehicle_id)
            .first()
            is not None
        )

    def get_active_by_vehicle(self, vehicle_id: UUID) -> Optional[ParkingSession]:
        """Find an active parking session for a given vehicle."""
        return (
            self.db.query(ParkingSession)
            .filter(
                ParkingSession.vehicle_id == vehicle_id,
                ParkingSession.status == "active",
            )
            .first()
        )

    def get_by_payment_reference(
        self, payment_reference: str
    ) -> Optional[ParkingSession]:
        """Find a parking session by its UPI payment_reference."""
        return (
            self.db.query(ParkingSession)
            .options(
                joinedload(ParkingSession.vehicle),
                joinedload(ParkingSession.slot),
            )
            .filter(ParkingSession.payment_reference == payment_reference)
            .first()
        )

    def create(self, session: ParkingSession) -> ParkingSession:
        """Insert a new parking session."""
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def update(self, session: ParkingSession) -> ParkingSession:
        """Persist updates to an existing parking session."""
        self.db.commit()
        self.db.refresh(session)
        return session

    def list_sessions(
        self,
        offset: int = 0,
        limit: int = 20,
        status: Optional[str] = None,
        vehicle_type: Optional[str] = None,
    ) -> Tuple[List[ParkingSession], int]:
        """Return paginated parking sessions with optional status and vehicle type filters."""
        query = self.db.query(ParkingSession).join(Vehicle).join(ParkingSlot)
        if status:
            query = query.filter(ParkingSession.status == status)
        if vehicle_type:
            query = query.filter(Vehicle.vehicle_type == vehicle_type)

        total = query.count()
        sessions = (
            query.options(
                joinedload(ParkingSession.vehicle),
                joinedload(ParkingSession.slot),
            )
            .order_by(ParkingSession.entry_time.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return sessions, total

    def get_active_sessions(self) -> List[ParkingSession]:
        """Return all currently active parking sessions."""
        return (
            self.db.query(ParkingSession)
            .options(
                joinedload(ParkingSession.vehicle),
                joinedload(ParkingSession.slot),
            )
            .filter(ParkingSession.status == "active")
            .order_by(ParkingSession.entry_time.desc())
            .all()
        )

    def count_active(self, vehicle_type: Optional[str] = None) -> int:
        """Count currently active parking sessions, optionally filtered by vehicle type."""
        query = self.db.query(func.count(ParkingSession.id)).filter(
            ParkingSession.status == "active"
        )
        if vehicle_type:
            query = query.join(Vehicle).filter(Vehicle.vehicle_type == vehicle_type)
        return query.scalar() or 0

    def get_sessions_by_date_range(
        self, start: datetime, end: datetime
    ) -> List[ParkingSession]:
        """Fetch all sessions whose entry_time falls within [start, end)."""
        return (
            self.db.query(ParkingSession)
            .options(
                joinedload(ParkingSession.vehicle),
                joinedload(ParkingSession.slot),
            )
            .filter(
                ParkingSession.entry_time >= start,
                ParkingSession.entry_time < end,
            )
            .order_by(ParkingSession.entry_time.asc())
            .all()
        )

    def get_completed_sessions_by_exit_range(
        self, start: datetime, end: datetime
    ) -> List[ParkingSession]:
        """Fetch completed sessions whose exit_time falls within [start, end)."""
        return (
            self.db.query(ParkingSession)
            .options(joinedload(ParkingSession.vehicle))
            .filter(
                ParkingSession.status == "completed",
                ParkingSession.exit_time.isnot(None),
                ParkingSession.exit_time >= start,
                ParkingSession.exit_time < end,
            )
            .all()
        )

    def get_daily_stats(self, target_date: date) -> Dict[str, Any]:
        """Aggregate entry, exit, and revenue stats for a single calendar date (UTC)."""
        start = datetime.combine(target_date, time.min, tzinfo=timezone.utc)
        end = datetime.combine(target_date, time.max, tzinfo=timezone.utc)

        entries = self.get_sessions_by_date_range(start, end)
        exits = self.get_completed_sessions_by_exit_range(start, end)

        hourly: Dict[int, Dict[str, Any]] = {
            h: {"hour": h, "entries": 0, "exits": 0, "revenue": 0.0}
            for h in range(24)
        }
        car_entries = 0
        bike_entries = 0

        for s in entries:
            entry_dt = s.entry_time
            if entry_dt.tzinfo is None:
                entry_dt = entry_dt.replace(tzinfo=timezone.utc)
            hourly[entry_dt.hour]["entries"] += 1
            if s.vehicle and s.vehicle.vehicle_type == "car":
                car_entries += 1
            elif s.vehicle and s.vehicle.vehicle_type == "bike":
                bike_entries += 1

        total_revenue = 0.0
        for s in exits:
            exit_dt = s.exit_time
            if exit_dt is not None:
                if exit_dt.tzinfo is None:
                    exit_dt = exit_dt.replace(tzinfo=timezone.utc)
                hourly[exit_dt.hour]["exits"] += 1
                fee = float(s.fee_amount or 0.0)
                hourly[exit_dt.hour]["revenue"] += fee
                total_revenue += fee

        return {
            "total_entries": len(entries),
            "total_exits": len(exits),
            "total_revenue": round(total_revenue, 2),
            "car_entries": car_entries,
            "bike_entries": bike_entries,
            "hourly_breakdown": [hourly[h] for h in range(24)],
        }

    def get_revenue_stats(self) -> Dict[str, Any]:
        """Compute overall revenue summary across all sessions."""
        sessions = (
            self.db.query(ParkingSession)
            .options(joinedload(ParkingSession.vehicle))
            .filter(ParkingSession.status == "completed")
            .all()
        )
        total_revenue = 0.0
        car_revenue = 0.0
        bike_revenue = 0.0
        paid_count = 0
        pending_count = 0

        for s in sessions:
            fee = float(s.fee_amount or 0.0)
            total_revenue += fee
            if s.vehicle and s.vehicle.vehicle_type == "car":
                car_revenue += fee
            elif s.vehicle and s.vehicle.vehicle_type == "bike":
                bike_revenue += fee
            if s.payment_status == "paid":
                paid_count += 1
            else:
                pending_count += 1

        all_pending = (
            self.db.query(func.count(ParkingSession.id))
            .filter(
                ParkingSession.status == "active",
                ParkingSession.payment_status == "pending",
            )
            .scalar()
            or 0
        )
        pending_count += all_pending

        tx_count = len(sessions)
        avg_fee = round(total_revenue / tx_count, 2) if tx_count > 0 else 0.0

        return {
            "total_revenue": round(total_revenue, 2),
            "total_transactions": tx_count,
            "car_revenue": round(car_revenue, 2),
            "bike_revenue": round(bike_revenue, 2),
            "average_fee": avg_fee,
            "paid_count": paid_count,
            "pending_count": pending_count,
        }

    def add_ticket(self, ticket: ParkingTicket) -> ParkingTicket:
        """Stage a new parking ticket in the current transaction (caller commits)."""
        self.db.add(ticket)
        self.db.flush()
        return ticket

    def get_ticket_by_session(self, session_id: UUID) -> Optional[ParkingTicket]:
        """Find a parking ticket by its session UUID."""
        return (
            self.db.query(ParkingTicket)
            .filter(ParkingTicket.session_id == session_id)
            .first()
        )
