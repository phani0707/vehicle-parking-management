"""
FastAPI application entry point.

Wires together configuration, structured logging, OpenTelemetry tracing,
Prometheus metrics, middleware, exception handlers, API routes, health checks,
and graceful startup/shutdown lifespan logic.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.exceptions import AppException
from app.database.session import SessionLocal, engine
from app.health.endpoints import router as health_router
from app.middleware.cors import setup_cors
from app.middleware.error_handler import (
    app_exception_handler,
    generic_exception_handler,
    validation_exception_handler,
)
from app.middleware.request_context import RequestContextMiddleware
from app.models import Base
from app.observability.logging import get_logger, setup_logging
from app.observability.metrics import (
    metrics_endpoint,
    record_app_start,
    setup_metrics,
    shutdown_metrics,
)
from app.observability.tracing import setup_tracing, shutdown_tracing
from app.services.auth_service import AuthService
from app.services.parking_service import ParkingService

settings = get_settings()


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Manage startup initialization and graceful shutdown."""
    logger = get_logger(__name__)
    logger.info(
        "Starting Vehicle Parking Management API",
        extra={"app": settings.app_name, "version": settings.app_version},
    )

    meter_provider = setup_metrics()
    record_app_start()

    # Ensure tables exist in dev/test; production deployments use Alembic migrations.
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        parking_service = ParkingService(db)
        parking_service.seed_parking_slots()
        AuthService(db).seed_superadmin()
        parking_service.update_metrics_gauges()
    finally:
        db.close()

    logger.info("Application startup complete")
    yield

    logger.info("Application shutting down gracefully")
    shutdown_metrics(meter_provider)
    shutdown_tracing(tracer_provider)
    engine.dispose()
    logger.info("Application shutdown complete")


app = FastAPI(
    title="Vehicle Parking Management System",
    description="Production-ready REST API for vehicle parking operations",
    version=settings.app_version,
    lifespan=lifespan,
)

# Logging & OpenTelemetry tracing must be wired before ASGI startup
setup_logging()

# Middleware
setup_cors(app)
app.add_middleware(RequestContextMiddleware)

# Exception handlers
app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Routes
app.include_router(api_v1_router)
app.include_router(health_router)
app.add_route("/metrics", metrics_endpoint, methods=["GET"])

# Instrument FastAPI, SQLAlchemy, and httpx before the application starts serving
tracer_provider = setup_tracing(fastapi_app=app, engine=engine)
