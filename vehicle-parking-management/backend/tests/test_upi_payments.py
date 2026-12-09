"""Tests for dynamic UPI QR generation, HMAC webhook verification, and payment settlement."""

import hashlib
import hmac
import json

from app.core.config import get_settings


def _sign_body(raw_body: bytes) -> str:
    secret = get_settings().payment_webhook_secret.encode("utf-8")
    return "sha256=" + hmac.new(secret, raw_body, hashlib.sha256).hexdigest()


def _create_exited_session(client, auth_headers, sample_vehicle):
    entry = client.post(
        "/api/v1/parking/entry",
        headers=auth_headers,
        json={"registration_number": sample_vehicle.registration_number},
    )
    assert entry.status_code == 201
    session_id = entry.json()["session"]["id"]

    exit_resp = client.post(
        f"/api/v1/parking/exit/{session_id}",
        headers=auth_headers,
    )
    assert exit_resp.status_code == 200
    return exit_resp.json()


def test_exit_generates_upi_qr_and_pending_status(client, auth_headers, sample_vehicle):
    exit_data = _create_exited_session(client, auth_headers, sample_vehicle)
    assert exit_data["payment_status"] == "pending"
    assert exit_data["payment_reference"].startswith("PKO-")
    assert "am=50.00" in exit_data["upi_uri"]
    assert "cu=INR" in exit_data["upi_uri"]
    assert len(exit_data["upi_qr_data"]) > 20


def test_upi_webhook_captured_with_valid_hmac(client, auth_headers, sample_vehicle):
    exit_data = _create_exited_session(client, auth_headers, sample_vehicle)
    payload = {
        "event": "payment.captured",
        "payment_reference": exit_data["payment_reference"],
        "amount": exit_data["fee_amount"],
        "currency": "INR",
        "gateway_txn_id": "pay_test_12345",
    }
    raw_body = json.dumps(payload).encode("utf-8")
    sig = _sign_body(raw_body)

    resp = client.post(
        "/api/v1/payments/upi-webhook",
        content=raw_body,
        headers={"Content-Type": "application/json", "X-Webhook-Signature": sig},
    )
    assert resp.status_code == 200
    assert resp.json()["payment_status"] == "paid"

    # Idempotent retry succeeds cleanly
    retry = client.post(
        "/api/v1/payments/upi-webhook",
        content=raw_body,
        headers={"Content-Type": "application/json", "X-Webhook-Signature": sig},
    )
    assert retry.status_code == 200
    assert retry.json()["payment_status"] == "paid"


def test_upi_webhook_rejects_invalid_or_missing_signature(
    client, auth_headers, sample_vehicle
):
    exit_data = _create_exited_session(client, auth_headers, sample_vehicle)
    raw_body = json.dumps(
        {
            "event": "payment.captured",
            "payment_reference": exit_data["payment_reference"],
            "amount": exit_data["fee_amount"],
            "currency": "INR",
        }
    ).encode("utf-8")

    missing = client.post(
        "/api/v1/payments/upi-webhook",
        content=raw_body,
        headers={"Content-Type": "application/json"},
    )
    assert missing.status_code == 401

    invalid = client.post(
        "/api/v1/payments/upi-webhook",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Webhook-Signature": "sha256=deadbeef",
        },
    )
    assert invalid.status_code == 401


def test_upi_webhook_rejects_amount_mismatch(client, auth_headers, sample_vehicle):
    exit_data = _create_exited_session(client, auth_headers, sample_vehicle)
    raw_body = json.dumps(
        {
            "event": "payment.captured",
            "payment_reference": exit_data["payment_reference"],
            "amount": 1.0,  # tampered amount
            "currency": "INR",
        }
    ).encode("utf-8")

    resp = client.post(
        "/api/v1/payments/upi-webhook",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Webhook-Signature": _sign_body(raw_body),
        },
    )
    assert resp.status_code == 422


def test_upi_webhook_failed_updates_status_and_metric(
    client, auth_headers, sample_vehicle
):
    exit_data = _create_exited_session(client, auth_headers, sample_vehicle)
    raw_body = json.dumps(
        {
            "event": "payment.failed",
            "payment_reference": exit_data["payment_reference"],
            "amount": exit_data["fee_amount"],
            "currency": "INR",
        }
    ).encode("utf-8")

    resp = client.post(
        "/api/v1/payments/upi-webhook",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Webhook-Signature": _sign_body(raw_body),
        },
    )
    assert resp.status_code == 200
    assert resp.json()["payment_status"] == "failed"

    metrics_text = client.get("/metrics").text
    assert 'parking_fee_failed_total{vehicle_type="car"}' in metrics_text


def test_manual_confirm_payment_fallback(client, auth_headers, sample_vehicle):
    exit_data = _create_exited_session(client, auth_headers, sample_vehicle)
    resp = client.post(
        f"/api/v1/parking/exit/{exit_data['session_id']}/confirm-payment",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["payment_status"] == "paid"
