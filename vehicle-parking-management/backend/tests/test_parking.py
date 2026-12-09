"""Parking entry, exit, slot allocation, sessions, and QR ticket tests."""


def test_vehicle_entry(client, auth_headers, sample_vehicle):
    resp = client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": sample_vehicle.registration_number},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["session"]["registration_number"] == "KA01AB1234"
    assert data["session"]["status"] == "active"
    assert data["session"]["slot_number"].startswith("C-")
    assert data["ticket"]["ticket_number"].startswith("TKT-")
    assert len(data["ticket"]["qr_code_data"]) > 20


def test_vehicle_entry_unregistered(client, auth_headers):
    resp = client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": "UNREG999"},
    )
    assert resp.status_code == 404


def test_vehicle_entry_already_parked(client, auth_headers, sample_vehicle):
    first = client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": sample_vehicle.registration_number},
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": sample_vehicle.registration_number},
    )
    assert second.status_code == 400
    assert second.json()["error_code"] == "PARKING_SESSION_ERROR"


def test_vehicle_exit(client, auth_headers, sample_vehicle):
    entry = client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": sample_vehicle.registration_number},
    )
    session_id = entry.json()["session"]["id"]

    exit_resp = client.post(
        f"/api/v1/parking/exit/{session_id}",
        headers=auth_headers,
    )
    assert exit_resp.status_code == 200
    data = exit_resp.json()
    assert data["fee_amount"] == 50.0  # Minimum 1 hour for car = INR 50
    assert data["fee_currency"] == "INR"
    assert data["payment_status"] == "pending"
    assert data["payment_reference"].startswith("PKO-")
    assert data["upi_uri"].startswith("upi://pay?")
    assert len(data["upi_qr_data"]) > 20


def test_vehicle_exit_already_completed(client, auth_headers, sample_vehicle):
    entry = client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": sample_vehicle.registration_number},
    )
    session_id = entry.json()["session"]["id"]

    first_exit = client.post(
        f"/api/v1/parking/exit/{session_id}", headers=auth_headers
    )
    assert first_exit.status_code == 200

    second_exit = client.post(
        f"/api/v1/parking/exit/{session_id}", headers=auth_headers
    )
    assert second_exit.status_code == 400


def test_slot_availability(client, auth_headers):
    resp = client.get("/api/v1/parking/slots", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_car_slots"] == 100
    assert data["total_bike_slots"] == 500
    assert data["total_slots"] == 600
    assert data["total_available"] == 600


def test_list_all_slots(client, auth_headers):
    resp = client.get(
        "/api/v1/parking/slots/all?slot_type=car&floor=1",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    slots = resp.json()
    assert len(slots) == 100
    assert slots[0]["floor"] == "1"


def test_list_sessions_and_active(client, auth_headers, sample_vehicle):
    client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": sample_vehicle.registration_number},
    )
    sessions_resp = client.get("/api/v1/parking/sessions", headers=auth_headers)
    assert sessions_resp.status_code == 200
    assert sessions_resp.json()["total"] == 1

    active_resp = client.get("/api/v1/parking/active", headers=auth_headers)
    assert active_resp.status_code == 200
    assert len(active_resp.json()) == 1


def test_get_ticket(client, auth_headers, sample_vehicle):
    entry = client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": sample_vehicle.registration_number},
    )
    session_id = entry.json()["session"]["id"]

    ticket_resp = client.get(
        f"/api/v1/parking/ticket/{session_id}", headers=auth_headers
    )
    assert ticket_resp.status_code == 200
    data = ticket_resp.json()
    assert data["registration_number"] == "KA01AB1234"
    assert data["floor"] == "1"
    assert len(data["qr_code_data"]) > 20
