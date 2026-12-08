"""Unit tests for INR parking fee calculation logic (₹50/hr car, ₹30/hr bike)."""

from datetime import datetime, timedelta, timezone

from app.services.parking_service import ParkingService


def test_car_one_hour(db_session):
    svc = ParkingService(db_session)
    entry = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)
    exit_t = entry + timedelta(hours=1)
    assert svc._calculate_fee(entry, exit_t, "car") == 50.0


def test_car_partial_hour_minimum_one_hour(db_session):
    svc = ParkingService(db_session)
    entry = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)
    exit_t = entry + timedelta(minutes=30)
    assert svc._calculate_fee(entry, exit_t, "car") == 50.0


def test_car_two_hours(db_session):
    svc = ParkingService(db_session)
    entry = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)
    exit_t = entry + timedelta(hours=2)
    assert svc._calculate_fee(entry, exit_t, "car") == 100.0


def test_car_90_minutes_rounds_up(db_session):
    svc = ParkingService(db_session)
    entry = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)
    exit_t = entry + timedelta(minutes=90)
    assert svc._calculate_fee(entry, exit_t, "car") == 100.0


def test_bike_one_hour(db_session):
    svc = ParkingService(db_session)
    entry = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)
    exit_t = entry + timedelta(hours=1)
    assert svc._calculate_fee(entry, exit_t, "bike") == 30.0


def test_bike_three_hours(db_session):
    svc = ParkingService(db_session)
    entry = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)
    exit_t = entry + timedelta(hours=3)
    assert svc._calculate_fee(entry, exit_t, "bike") == 90.0


def test_bike_partial_hour(db_session):
    svc = ParkingService(db_session)
    entry = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)
    exit_t = entry + timedelta(minutes=15)
    assert svc._calculate_fee(entry, exit_t, "bike") == 30.0


def test_car_long_stay_24_hours(db_session):
    svc = ParkingService(db_session)
    entry = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)
    exit_t = entry + timedelta(hours=24)
    assert svc._calculate_fee(entry, exit_t, "car") == 1200.0
