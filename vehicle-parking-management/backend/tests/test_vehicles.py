"""Vehicle registration, listing, search, update, and deletion tests."""


def test_register_vehicle(client, auth_headers):
    resp = client.post(
        "/api/v1/vehicles/",
        headers=auth_headers,
        json={
            "registration_number": "mh12de1433",
            "vehicle_type": "car",
            "owner_name": "Aarav Sharma",
            "owner_phone": "9876543210",
            "owner_email": "aarav@example.com",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["registration_number"] == "MH12DE1433"
    assert data["vehicle_type"] == "car"
    assert data["owner_name"] == "Aarav Sharma"


def test_register_duplicate_vehicle(client, auth_headers, sample_vehicle):
    resp = client.post(
        "/api/v1/vehicles/",
        headers=auth_headers,
        json={
            "registration_number": sample_vehicle.registration_number,
            "vehicle_type": "car",
            "owner_name": "Duplicate Owner",
            "owner_phone": "9999999999",
        },
    )
    assert resp.status_code == 409


def test_list_vehicles(client, auth_headers, sample_vehicle):
    resp = client.get("/api/v1/vehicles/", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["page"] == 1
    assert len(data["items"]) == 1


def test_list_vehicles_filter_by_type(client, auth_headers, sample_vehicle):
    client.post(
        "/api/v1/vehicles/",
        headers=auth_headers,
        json={
            "registration_number": "KA05XY9999",
            "vehicle_type": "bike",
            "owner_name": "Bike Rider",
            "owner_phone": "9111111111",
        },
    )
    car_resp = client.get(
        "/api/v1/vehicles/?vehicle_type=car", headers=auth_headers
    )
    assert car_resp.status_code == 200
    assert car_resp.json()["total"] == 1
    assert car_resp.json()["items"][0]["vehicle_type"] == "car"


def test_get_vehicle(client, auth_headers, sample_vehicle):
    resp = client.get(
        f"/api/v1/vehicles/{sample_vehicle.id}", headers=auth_headers
    )
    assert resp.status_code == 200
    assert resp.json()["registration_number"] == "KA01AB1234"


def test_get_vehicle_not_found(client, auth_headers):
    resp = client.get(
        "/api/v1/vehicles/00000000-0000-0000-0000-000000000000",
        headers=auth_headers,
    )
    assert resp.status_code == 404


def test_update_vehicle(client, auth_headers, sample_vehicle):
    resp = client.put(
        f"/api/v1/vehicles/{sample_vehicle.id}",
        headers=auth_headers,
        json={"owner_name": "Updated Owner", "owner_phone": "9000000000"},
    )
    assert resp.status_code == 200
    assert resp.json()["owner_name"] == "Updated Owner"
    assert resp.json()["owner_phone"] == "9000000000"


def test_delete_vehicle(client, auth_headers, sample_vehicle):
    resp = client.delete(
        f"/api/v1/vehicles/{sample_vehicle.id}", headers=auth_headers
    )
    assert resp.status_code == 200

    fetch = client.get(
        f"/api/v1/vehicles/{sample_vehicle.id}", headers=auth_headers
    )
    assert fetch.status_code == 404


def test_search_vehicles(client, auth_headers, sample_vehicle):
    resp = client.get("/api/v1/vehicles/search?q=KA01", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["total"] == 1


def test_vehicle_endpoints_require_auth(client):
    resp = client.get("/api/v1/vehicles/")
    assert resp.status_code in (401, 403)
