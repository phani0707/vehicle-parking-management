"""
Pytest configuration and shared fixtures for backend tests.

Uses an isolated temporary SQLite database per test so all unit and
integration tests run cleanly without requiring PostgreSQL.
"""

import os

# Configure test environment before importing application modules.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["OTEL_TRACES_ENABLED"] = "false"
os.environ["OTEL_METRICS_ENABLED"] = "false"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.main as app_main
from app.core.config import get_settings
from app.core.security import hash_password
from app.database.base import Base
from app.database.session import get_db
from app.models.user import User
from app.models.vehicle import Vehicle
from app.observability.metrics import record_app_start
from app.services.parking_service import ParkingService

get_settings.cache_clear()


@pytest.fixture(scope="function")
def db_engine(tmp_path):
    """Create a fresh SQLite file engine per test function."""
    db_file = tmp_path / "test_parking.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=test_engine)
    yield test_engine
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Provide an isolated SQLAlchemy session with seeded parking slots."""
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=db_engine
    )
    session = TestingSessionLocal()
    ParkingService(session).seed_parking_slots()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db_engine, db_session, monkeypatch):
    """Provide a FastAPI TestClient wired to the isolated test DB."""
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=db_engine
    )
    monkeypatch.setattr(app_main, "engine", db_engine)
    monkeypatch.setattr(app_main, "SessionLocal", TestingSessionLocal)

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app_main.app.dependency_overrides[get_db] = _override_get_db
    record_app_start()
    with TestClient(app_main.app, raise_server_exceptions=False) as test_client:
        yield test_client
    app_main.app.dependency_overrides.clear()


@pytest.fixture
def superadmin_user(db_session):
    """Return the seeded superadmin user (or create it if not yet seeded)."""
    existing = db_session.query(User).filter(User.username == "admin").first()
    if existing:
        return existing

    user = User(
        username="admin",
        email="admin@parking.example",
        hashed_password=hash_password("Admin@123456"),
        role="superadmin",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def auth_headers(client, superadmin_user):
    """Return Authorization headers with a valid superadmin JWT token."""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "Admin@123456"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_vehicle(db_session):
    """Create and return a sample registered car."""
    vehicle = Vehicle(
        registration_number="KA01AB1234",
        vehicle_type="car",
        owner_name="Test Owner",
        owner_phone="9876543210",
        owner_email="owner@example.com",
    )
    db_session.add(vehicle)
    db_session.commit()
    db_session.refresh(vehicle)
    return vehicle
