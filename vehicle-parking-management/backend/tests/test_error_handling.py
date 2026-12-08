"""Centralized error handling and input validation tests."""


def test_404_returns_structured_error(client, auth_headers):
    resp = client.get(
        "/api/v1/vehicles/00000000-0000-0000-0000-000000000000",
        headers=auth_headers,
    )
    assert resp.status_code == 404
    data = resp.json()
    assert data["error_code"] == "NOT_FOUND"
    assert "message" in data
    assert "timestamp" in data


def test_422_validation_error(client, auth_headers):
    resp = client.post(
        "/api/v1/vehicles/",
        headers=auth_headers,
        json={"registration_number": "KA01", "vehicle_type": "truck"},
    )
    assert resp.status_code == 422
    data = resp.json()
    assert data["error_code"] == "VALIDATION_ERROR"
    assert "errors" in data["details"]


def test_409_conflict_error(client, auth_headers, sample_vehicle):
    resp = client.post(
        "/api/v1/vehicles/",
        headers=auth_headers,
        json={
            "registration_number": sample_vehicle.registration_number,
            "vehicle_type": "car",
            "owner_name": "Another",
            "owner_phone": "9999999999",
        },
    )
    assert resp.status_code == 409
    assert resp.json()["error_code"] == "CONFLICT"


def test_error_response_no_sensitive_data(client, auth_headers):
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "SuperSecretWrongPassword"},
    )
    assert resp.status_code == 401
    text = resp.text
    assert "SuperSecretWrongPassword" not in text
    assert "Traceback" not in text


def test_invalid_uuid_format(client, auth_headers):
    resp = client.get("/api/v1/vehicles/not-a-uuid", headers=auth_headers)
    assert resp.status_code == 422
    assert resp.json()["error_code"] == "VALIDATION_ERROR"
