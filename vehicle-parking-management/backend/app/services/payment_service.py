"""
UPI payment QR generation, gateway integration, and HMAC webhook verification service.
"""

import base64
import hashlib
import hmac
import io
from typing import Optional, Tuple
from urllib.parse import urlencode
from uuid import UUID

import httpx
import qrcode
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import (
    AppException,
    NotFoundException,
    ParkingSessionException,
    UnauthorizedException,
    ValidationException,
)
from app.models.parking_session import ParkingSession
from app.observability.logging import get_logger
from app.observability.metrics import (
    PARKING_FEE_FAILED_TOTAL,
    PARKING_FEE_TOTAL,
)
from app.observability.tracing import get_tracer
from app.repositories.parking_session_repository import ParkingSessionRepository
from app.schemas.parking import UpiWebhookPayload

logger = get_logger(__name__)
tracer = get_tracer(__name__)


class PaymentService:
    """Manages dynamic UPI QR codes, gateway callbacks, and manual confirmation."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.session_repo = ParkingSessionRepository(db)
        self.settings = get_settings()

    def build_upi_uri(
        self,
        payment_reference: str,
        amount: float,
        currency: str = "INR",
    ) -> str:
        """Build an NPCI-compliant UPI deep-link URI for the exact fee amount."""
        query = urlencode(
            {
                "pa": self.settings.upi_merchant_vpa,
                "pn": self.settings.upi_merchant_name,
                "tr": payment_reference,
                "tn": f"Parking Fee {payment_reference}",
                "am": f"{amount:.2f}",
                "cu": currency,
            }
        )
        return f"upi://pay?{query}"

    @staticmethod
    def _encode_qr_base64(payload: str) -> str:
        """Render a string payload as a base64-encoded PNG QR code."""
        qr_image = qrcode.make(payload)
        buffer = io.BytesIO()
        qr_image.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    def create_upi_payment_qr(
        self, session: ParkingSession
    ) -> Tuple[str, str, str]:
        """Generate a dynamic UPI payment reference, URI, and base64 QR PNG.

        If UPI_PAYMENT_GATEWAY_URL is configured, requests a dynamic QR payload
        from the external gateway over httpx (automatically OTel-traced).
        Otherwise builds a standard NPCI upi://pay QR locally.
        """
        with tracer.start_as_current_span("payment.create_upi_qr") as span:
            payment_ref = session.payment_reference or f"PKO-{session.id.hex[:12].upper()}"
            amount = float(session.fee_amount or 0.0)
            currency = session.fee_currency

            span.set_attribute("payment.currency", currency)
            span.set_attribute("payment.amount", amount)

            upi_uri = self.build_upi_uri(payment_ref, amount, currency)

            if self.settings.upi_payment_gateway_url:
                headers = {}
                if self.settings.upi_payment_gateway_api_key:
                    headers["Authorization"] = (
                        f"Bearer {self.settings.upi_payment_gateway_api_key}"
                    )
                try:
                    with httpx.Client(timeout=5.0) as client:
                        resp = client.post(
                            self.settings.upi_payment_gateway_url,
                            headers=headers,
                            json={
                                "payment_reference": payment_ref,
                                "amount": amount,
                                "currency": currency,
                            },
                        )
                        resp.raise_for_status()
                        gateway_data = resp.json()
                        upi_uri = gateway_data.get("upi_uri", upi_uri)
                except httpx.HTTPError as exc:
                    logger.error(
                        "External UPI gateway request failed",
                        extra={"status": getattr(exc, "response", None) and exc.response.status_code},
                    )
                    raise AppException(
                        status_code=502,
                        error_code="PAYMENT_GATEWAY_ERROR",
                        message="Unable to generate dynamic UPI QR from payment gateway.",
                    )

            qr_base64 = self._encode_qr_base64(upi_uri)
            session.payment_reference = payment_ref
            session.upi_qr_data = qr_base64
            return payment_ref, upi_uri, qr_base64

    def verify_webhook_signature(
        self, raw_body: bytes, signature_header: Optional[str]
    ) -> None:
        """Verify HMAC-SHA256 webhook signature using constant-time comparison."""
        if not signature_header:
            raise UnauthorizedException("Missing webhook signature.")

        provided = signature_header.strip()
        if provided.startswith("sha256="):
            provided = provided[len("sha256="):]

        expected = hmac.new(
            self.settings.payment_webhook_secret.encode("utf-8"),
            raw_body,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected, provided):
            logger.warning("Rejected UPI webhook due to invalid signature")
            raise UnauthorizedException("Invalid webhook signature.")

    def handle_upi_webhook(self, payload: UpiWebhookPayload) -> ParkingSession:
        """Process a verified gateway webhook event and update payment_status."""
        with tracer.start_as_current_span("payment.upi_webhook") as span:
            span.set_attribute("payment.event", payload.event)

            session = self.session_repo.get_by_payment_reference(
                payload.payment_reference
            )
            if not session:
                raise NotFoundException("Parking session", payload.payment_reference)

            if session.status != "completed":
                raise ParkingSessionException(
                    "Cannot settle payment for an active parking session."
                )

            vehicle_type = (
                session.vehicle.vehicle_type if session.vehicle else "unknown"
            )
            expected_amount = float(session.fee_amount or 0.0)

            if payload.currency.upper() != session.fee_currency.upper():
                raise ValidationException("Webhook currency does not match session fee.")

            if abs(payload.amount - expected_amount) >= 0.01:
                raise ValidationException("Webhook amount does not match session fee.")

            # Idempotent handling if gateway retries a captured webhook
            if payload.event == "payment.captured":
                if session.payment_status == "paid":
                    return session
                session.payment_status = "paid"
                updated = self.session_repo.update(session)
                PARKING_FEE_TOTAL.labels(
                    vehicle_type=vehicle_type, currency=session.fee_currency
                ).inc(expected_amount)
                logger.info(
                    "UPI payment captured via webhook",
                    extra={
                        "vehicle_type": vehicle_type,
                        "fee_amount": expected_amount,
                        "currency": session.fee_currency,
                    },
                )
                return updated

            # payment.failed
            if session.payment_status == "paid":
                raise ParkingSessionException("Session payment is already marked paid.")

            session.payment_status = "failed"
            updated = self.session_repo.update(session)
            PARKING_FEE_FAILED_TOTAL.labels(vehicle_type=vehicle_type).inc()
            logger.warning(
                "UPI payment failed via webhook",
                extra={"vehicle_type": vehicle_type},
            )
            return updated

    def confirm_manual_payment(self, session_id: UUID) -> ParkingSession:
        """Operator fallback to mark a completed session's UPI fee as paid."""
        with tracer.start_as_current_span("payment.manual_confirm"):
            session = self.session_repo.get_by_id(session_id)
            if not session:
                raise NotFoundException("Parking session", str(session_id))

            if session.status != "completed":
                raise ParkingSessionException(
                    "Process vehicle exit before confirming payment."
                )

            if session.payment_status == "paid":
                return session

            vehicle_type = (
                session.vehicle.vehicle_type if session.vehicle else "unknown"
            )
            amount = float(session.fee_amount or 0.0)
            session.payment_status = "paid"
            updated = self.session_repo.update(session)
            PARKING_FEE_TOTAL.labels(
                vehicle_type=vehicle_type, currency=session.fee_currency
            ).inc(amount)
            logger.info(
                "UPI payment confirmed by operator",
                extra={
                    "vehicle_type": vehicle_type,
                    "fee_amount": amount,
                    "currency": session.fee_currency,
                },
            )
            return updated
