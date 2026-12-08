"""Liveness (/health) and readiness (/ready) endpoint tests."""

from sqlalchemy.exc import OperationalError


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["service"] == "vehicle-parking-management"


def test_ready_endpoint(client):
    resp = client.get("/ready")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ready"
    assert data["database"] == "connected"


def test_ready_endpoint_db_failure(client, db_session, monkeypatch):
    def _fail(*args, **kwargs):
        raise OperationalError("SELECT 1", {}, Exception("DB down"))

    monkeypatch.setattr(db_session, "execute", _fail)
    resp = client.get("/ready")
    assert resp.status_code == 503
    data = resp.json()
    assert data["status"] == "not_ready"
    assert data["database"] == "disconnected"
