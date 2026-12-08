"""
Health and readiness endpoints for Kubernetes / container probes.

- /health (Liveness): checks only that the application process is alive.
  Never depends on external systems such as PostgreSQL.
- /ready (Readiness): verifies database connectivity before accepting traffic.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.observability.logging import get_logger
from app.observability.metrics import DB_CONNECTION_ERRORS_TOTAL
from app.schemas.common import HealthResponse, ReadinessResponse

router = APIRouter(tags=["Health"])
logger = get_logger(__name__)


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Liveness probe endpoint — always returns 200 if process is running."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/ready", response_model=ReadinessResponse)
def readiness_check(db: Session = Depends(get_db)):
    """Readiness probe endpoint — verifies PostgreSQL connectivity."""
    now = datetime.now(timezone.utc)
    try:
        db.execute(text("SELECT 1"))
        return ReadinessResponse(
            status="ready",
            database="connected",
            timestamp=now,
        )
    except SQLAlchemyError:
        DB_CONNECTION_ERRORS_TOTAL.inc()
        logger.error("Readiness check failed: database unreachable")
        payload = ReadinessResponse(
            status="not_ready",
            database="disconnected",
            timestamp=now,
        )
        return JSONResponse(status_code=503, content=payload.model_dump(mode="json"))
