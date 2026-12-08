"""Authentication and role-based authorization tests."""


def test_login_success(client, superadmin_user):
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "Admin@123456"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] > 0


def test_login_wrong_password(client, superadmin_user):
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "WrongPassword!"},
    )
    assert resp.status_code == 401
    assert resp.json()["error_code"] == "UNAUTHORIZED"


def test_login_nonexistent_user(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "unknown_user", "password": "SomePassword123"},
    )
    assert resp.status_code == 401


def test_get_profile(client, auth_headers):
    resp = client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["username"] == "admin"
    assert data["role"] == "superadmin"
    assert "hashed_password" not in data


def test_get_profile_no_token(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code in (401, 403)


def test_register_admin_as_superadmin(client, auth_headers):
    resp = client.post(
        "/api/v1/auth/register",
        headers=auth_headers,
        json={
            "username": "operator1",
            "email": "operator1@example.com",
            "password": "Operator@123",
            "role": "admin",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["username"] == "operator1"
    assert data["role"] == "admin"
    assert "hashed_password" not in data


def test_register_admin_duplicate_username(client, auth_headers):
    payload = {
        "username": "operator2",
        "email": "operator2@example.com",
        "password": "Operator@123",
        "role": "admin",
    }
    first = client.post("/api/v1/auth/register", headers=auth_headers, json=payload)
    assert first.status_code == 201

    second = client.post(
        "/api/v1/auth/register",
        headers=auth_headers,
        json={**payload, "email": "other@example.com"},
    )
    assert second.status_code == 409


def test_register_admin_as_regular_admin(client, auth_headers):
    # Create regular admin
    client.post(
        "/api/v1/auth/register",
        headers=auth_headers,
        json={
            "username": "regular_admin",
            "email": "regular@example.com",
            "password": "Password@123",
            "role": "admin",
        },
    )
    # Login as regular admin
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"username": "regular_admin", "password": "Password@123"},
    )
    regular_token = login_resp.json()["access_token"]

    # Attempt to register another admin -> forbidden
    resp = client.post(
        "/api/v1/auth/register",
        headers={"Authorization": f"Bearer {regular_token}"},
        json={
            "username": "another_admin",
            "email": "another@example.com",
            "password": "Password@123",
            "role": "admin",
        },
    )
    assert resp.status_code == 403
