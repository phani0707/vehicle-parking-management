"""Daily, weekly, monthly, and revenue report endpoint tests."""

from datetime import datetime, timezone


def test_daily_report(client, auth_headers, sample_vehicle):
    entry = client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": sample_vehicle.registration_number},
    )
    session_id = entry.json()["session"]["id"]
    client.post(f"/api/v1/parking/exit/{session_id}", headers=auth_headers)
    client.post(
        f"/api/v1/parking/exit/{session_id}/confirm-payment",
        headers=auth_headers,
    )

    today_str = datetime.now(timezone.utc).date().isoformat()
    resp = client.get(
        f"/api/v1/reports/daily?report_date={today_str}", headers=auth_headers
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_entries"] == 1
    assert data["total_exits"] == 1
    assert data["total_revenue"] == 50.0
    assert data["currency"] == "INR"
    assert len(data["hourly_breakdown"]) == 24


def test_weekly_report(client, auth_headers):
    resp = client.get(
        "/api/v1/reports/weekly?start_date=2026-11-16", headers=auth_headers
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["daily_revenue"]) == 7
    assert data["currency"] == "INR"


def test_monthly_report(client, auth_headers):
    resp = client.get(
        "/api/v1/reports/monthly?year=2026&month=11", headers=auth_headers
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["year"] == 2026
    assert data["month"] == 11
    assert data["currency"] == "INR"


def test_revenue_report(client, auth_headers, sample_vehicle):
    entry = client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": sample_vehicle.registration_number},
    )
    session_id = entry.json()["session"]["id"]
    client.post(f"/api/v1/parking/exit/{session_id}", headers=auth_headers)
    client.post(
        f"/api/v1/parking/exit/{session_id}/confirm-payment",
        headers=auth_headers,
    )

    resp = client.get("/api/v1/reports/revenue", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_revenue"] == 50.0
    assert data["car_revenue"] == 50.0
    assert data["bike_revenue"] == 0.0
    assert data["paid_count"] == 1


def test_reports_require_auth(client):
    resp = client.get("/api/v1/reports/revenue")
    assert resp.status_code in (401, 403)
