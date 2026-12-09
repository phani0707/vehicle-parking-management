"""
Application configuration loaded from environment variables.

Uses pydantic-settings to read values from .env or OS environment.
Every config value has a sensible development default but MUST be
overridden for production through environment variables or a .env file.
"""

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings.

    Values are loaded from environment variables. A .env file in the
    backend/ directory is also read automatically during local development.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # --- Application ---
    app_name: str = "vehicle-parking-management"
    app_version: str = "1.0.0"
    app_env: str = "development"
    debug: bool = False

    # --- Server ---
    host: str = "0.0.0.0"
    port: int = 8000

    # --- Database ---
    database_url: str = "postgresql://parking_user:parking_pass@localhost:5432/parking_db"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30
    db_pool_recycle: int = 1800

    # --- Authentication ---
    jwt_secret_key: str = "change-me-to-a-random-secret-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60

    # --- CORS ---
    cors_allowed_origins: str = "http://localhost:3000,http://localhost:5173"

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def _parse_cors(cls, v: str) -> str:  # noqa: N805
        """Keep the raw string; we split it when needed."""
        return v

    @property
    def cors_origins_list(self) -> List[str]:
        """Return allowed CORS origins as a list."""
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    # --- Logging ---
    log_level: str = "INFO"

    # --- OpenTelemetry ---
    otel_service_name: str = "vehicle-parking-management"
    otel_service_version: str = "1.0.0"
    otel_environment: str = "development"
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    otel_exporter_otlp_protocol: str = "grpc"
    otel_traces_enabled: bool = True
    otel_metrics_enabled: bool = True
    otel_metrics_export_interval_ms: int = 60000

    # --- Parking Configuration ---
    car_hourly_rate: float = 50.00
    bike_hourly_rate: float = 30.00
    total_car_slots: int = 100
    total_bike_slots: int = 500
    fee_currency: str = "INR"

    # --- UPI Payment & Gateway Webhook Configuration ---
    upi_merchant_vpa: str = "parkops@upi"
    upi_merchant_name: str = "ParkOps Parking"
    upi_payment_gateway_url: str = ""
    upi_payment_gateway_api_key: str = ""
    payment_webhook_secret: str = "change-me-webhook-secret-in-production"


@lru_cache()
def get_settings() -> Settings:
    """Return a cached Settings instance.

    Using lru_cache means the .env file and environment are read once
    and the same Settings object is reused throughout the application.
    """
    return Settings()
