"""Tests for transactional entry/exit, ticket numbering, vehicle deletion rules,
and the production configuration guard."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.core.exceptions import AppException
from app.models.parking_session import ParkingSession
from app.models.parking_slot import ParkingSlot
from app.models.vehicle import Vehicle
from app.services.payment_service import PaymentService
from app.services.ticket_service import TicketService


def _enter(client, headers, reg):
    return client.post(
        "/api/v1/parking/entry", headers=headers, json={"registration_number": reg}
    )


def _slot(db_session, number):
    db_session.expire_all()
    return db_session.query(ParkingSlot).filter_by(slot_number=number).one()


def _add_car(db_session, reg):
    vehicle = Vehicle(
        registration_number=reg,
        vehicle_type="car",
        owner_name="Second Owner",
        owner_phone="9000000000",
    )
    db_session.add(vehicle)
    db_session.commit()
    return vehicle


# --- Entry / exit atomicity -------------------------------------------------


def test_entry_failure_rolls_back_slot_and_session(
    client, auth_headers, sample_vehicle, db_session, monkeypatch
):
    def boom(*args, **kwargs):
        raise RuntimeError("ticket generation failed")

    monkeypatch.setattr(TicketService, "generate_ticket", boom)

    resp = _enter(client, auth_headers, sample_vehicle.registration_number)
    assert resp.status_code == 500

    assert _slot(db_session, "C-001").status == "available"
    assert db_session.query(ParkingSession).count() == 0


def test_exit_failure_keeps_session_active_and_slot_occupied(
    client, auth_headers, sample_vehicle, db_session, monkeypatch
):
    entry = _enter(client, auth_headers, sample_vehicle.registration_number)
    session_id = entry.json()["session"]["id"]

    def gateway_down(self, session):
        raise AppException(status_code=502, error_code="PAYMENT_GATEWAY_ERROR")

    monkeypatch.setattr(PaymentService, "create_upi_payment_qr", gateway_down)

    resp = client.post(f"/api/v1/parking/exit/{session_id}", headers=auth_headers)
    assert resp.status_code == 502

    db_session.expire_all()
    session = db_session.query(ParkingSession).one()
    assert session.status == "active"
    assert session.exit_time is None
    assert session.fee_amount is None
    assert _slot(db_session, "C-001").status == "occupied"

    # The session can still be exited once the gateway recovers.
    monkeypatch.undo()
    retry = client.post(f"/api/v1/parking/exit/{session_id}", headers=auth_headers)
    assert retry.status_code == 200
    assert _slot(db_session, "C-001").status == "available"


def test_ticket_numbers_are_unique_and_session_based(
    client, auth_headers, sample_vehicle, db_session
):
    _add_car(db_session, "KA02CD5678")
    first = _enter(client, auth_headers, sample_vehicle.registration_number).json()
    second = _enter(client, auth_headers, "KA02CD5678").json()

    t1 = first["ticket"]["ticket_number"]
    t2 = second["ticket"]["ticket_number"]
    assert t1 != t2
    assert t1.startswith("TKT-")
    assert t1.endswith(first["session"]["id"].replace("-", "")[:12].upper())
    assert first["session"]["slot_number"] != second["session"]["slot_number"]


# --- One active session per vehicle -----------------------------------------


def test_database_rejects_second_active_session(db_session, sample_vehicle):
    slots = db_session.query(ParkingSlot).filter_by(slot_type="car").limit(2).all()
    now = datetime.now(timezone.utc)
    db_session.add(
        ParkingSession(vehicle_id=sample_vehicle.id, slot_id=slots[0].id, entry_time=now)
    )
    db_session.commit()

    db_session.add(
        ParkingSession(vehicle_id=sample_vehicle.id, slot_id=slots[1].id, entry_time=now)
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_concurrent_duplicate_entry_maps_to_session_error(
    client, auth_headers, sample_vehicle, db_session, monkeypatch
):
    """Simulate the race: the pre-check misses the other request's active session."""
    assert _enter(client, auth_headers, sample_vehicle.registration_number).status_code == 201

    from app.repositories.parking_session_repository import ParkingSessionRepository

    monkeypatch.setattr(
        ParkingSessionRepository, "get_active_by_vehicle", lambda self, vid: None
    )
    resp = _enter(client, auth_headers, sample_vehicle.registration_number)
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "PARKING_SESSION_ERROR"

    # The rolled-back attempt must not leave a second slot occupied.
    db_session.expire_all()
    occupied = db_session.query(ParkingSlot).filter_by(status="occupied").count()
    assert occupied == 1


# --- Vehicle deletion -------------------------------------------------------


def test_delete_parked_vehicle_is_rejected(client, auth_headers, sample_vehicle):
    _enter(client, auth_headers, sample_vehicle.registration_number)
    resp = client.delete(f"/api/v1/vehicles/{sample_vehicle.id}", headers=auth_headers)
    assert resp.status_code == 409
    assert "parked" in resp.json()["message"]


def test_delete_vehicle_with_history_is_rejected(
    client, auth_headers, sample_vehicle, db_session
):
    entry = _enter(client, auth_headers, sample_vehicle.registration_number)
    session_id = entry.json()["session"]["id"]
    client.post(f"/api/v1/parking/exit/{session_id}", headers=auth_headers)

    resp = client.delete(f"/api/v1/vehicles/{sample_vehicle.id}", headers=auth_headers)
    assert resp.status_code == 409
    assert "history" in resp.json()["message"]
    db_session.expire_all()
    assert db_session.query(ParkingSession).count() == 1


# --- Production configuration guard -----------------------------------------

_SAFE = {
    "jwt_secret_key": "x" * 40,
    "payment_webhook_secret": "gateway-secret",
    "initial_admin_password": "A-Strong-Password-1",
}


def test_production_refuses_default_secrets():
    with pytest.raises(ValidationError) as exc:
        Settings(app_env="production", _env_file=None)
    message = str(exc.value)
    assert "JWT_SECRET_KEY" in message
    assert "PAYMENT_WEBHOOK_SECRET" in message
    assert "INITIAL_ADMIN_PASSWORD" in message


@pytest.mark.parametrize("field", sorted(_SAFE))
def test_production_refuses_each_default(field):
    values = dict(_SAFE)
    values.pop(field)
    with pytest.raises(ValidationError):
        Settings(app_env="production", _env_file=None, **values)


def test_production_rejects_short_jwt_secret():
    with pytest.raises(ValidationError):
        Settings(
            app_env="production", _env_file=None, **{**_SAFE, "jwt_secret_key": "short"}
        )


def test_production_accepts_configured_secrets():
    settings = Settings(app_env="PROD", _env_file=None, **_SAFE)
    assert settings.is_production


def test_development_allows_defaults():
    assert not Settings(app_env="development", _env_file=None).is_production
