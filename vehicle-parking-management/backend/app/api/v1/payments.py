"""
Payment webhook routes for automated UPI gateway settlement.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Header, Request
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.exceptions import ValidationException
from app.schemas.parking import PaymentStatusResponse, UpiWebhookPayload
from app.services.payment_service import PaymentService

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/upi-webhook", response_model=PaymentStatusResponse)
async def upi_payment_webhook(
    request: Request,
    x_webhook_signature: Optional[str] = Header(default=None, alias="X-Webhook-Signature"),
    db: Session = Depends(get_db),
) -> PaymentStatusResponse:
    """Receive and verify HMAC-SHA256 signed UPI payment callbacks."""
    raw_body = await request.body()
    payment_service = PaymentService(db)
    payment_service.verify_webhook_signature(raw_body, x_webhook_signature)

    try:
        payload = UpiWebhookPayload.model_validate_json(raw_body)
    except ValidationError as exc:
        raise ValidationException(
            "Invalid webhook payload.",
            details={"errors": [{"field": ".".join(str(x) for x in e["loc"]), "message": e["msg"]} for e in exc.errors()]},
        ) from exc

    session = payment_service.handle_upi_webhook(payload)
    return PaymentStatusResponse(
        session_id=session.id,
        payment_reference=session.payment_reference,
        payment_status=session.payment_status,
        fee_amount=session.fee_amount,
        fee_currency=session.fee_currency,
    )
