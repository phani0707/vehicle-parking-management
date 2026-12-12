"""
Authentication and admin user management service.
"""

from typing import Optional, Tuple
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import DEFAULT_ADMIN_PASSWORD, get_settings
from app.core.exceptions import (
    ConflictException,
    ForbiddenException,
    UnauthorizedException,
)
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.observability.logging import get_logger
from app.observability.tracing import get_tracer
from app.repositories.user_repository import UserRepository
from app.schemas.auth import UserCreate

logger = get_logger(__name__)
tracer = get_tracer(__name__)


class AuthService:
    """Handles login, token creation/validation, and admin account registration."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.settings = get_settings()

    def authenticate(self, username: str, password: str) -> User:
        """Validate username and password and return the active User."""
        with tracer.start_as_current_span("auth.authenticate") as span:
            user = self.user_repo.get_by_username(username)
            if not user or not verify_password(password, user.hashed_password):
                span.set_attribute("auth.success", False)
                logger.warning("Authentication failed: invalid credentials")
                raise UnauthorizedException("Invalid username or password.")

            if not user.is_active:
                span.set_attribute("auth.success", False)
                logger.warning("Authentication failed: user account inactive")
                raise UnauthorizedException("User account is inactive.")

            span.set_attribute("auth.success", True)
            span.set_attribute("auth.role", user.role)
            logger.info("Admin authenticated successfully", extra={"role": user.role})
            return user

    def create_token(self, user: User) -> Tuple[str, int]:
        """Generate a signed JWT access token and return (token, expires_in_seconds)."""
        token = create_access_token(
            data={"sub": str(user.id), "role": user.role}
        )
        expires_in = self.settings.jwt_expiration_minutes * 60
        return token, expires_in

    def register_admin(self, data: UserCreate, current_user: User) -> User:
        """Register a new admin user (superadmin role required)."""
        with tracer.start_as_current_span("auth.register_admin") as span:
            if current_user.role != "superadmin":
                raise ForbiddenException("Only superadmin users can register new admins.")

            if self.user_repo.get_by_username(data.username):
                raise ConflictException("Username already exists.")

            if self.user_repo.get_by_email(data.email):
                raise ConflictException("Email already exists.")

            user = User(
                username=data.username,
                email=data.email,
                hashed_password=hash_password(data.password),
                role=data.role,
                is_active=True,
            )
            created = self.user_repo.create(user)
            span.set_attribute("auth.created_role", created.role)
            logger.info(
                "Registered new admin account",
                extra={"username": created.username, "role": created.role},
            )
            return created

    def get_current_user(self, token: str) -> User:
        """Decode JWT token and return the corresponding active User."""
        payload = decode_access_token(token)
        if not payload or "sub" not in payload:
            raise UnauthorizedException("Invalid or expired authentication token.")

        try:
            user_id = UUID(payload["sub"])
        except (ValueError, TypeError):
            raise UnauthorizedException("Invalid authentication token subject.")

        user = self.user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise UnauthorizedException("User not found or inactive.")
        return user

    def seed_superadmin(self) -> Optional[User]:
        """Create the initial superadmin account if no users exist yet."""
        if self.user_repo.exists_any():
            return None

        settings = self.settings
        default_user = User(
            username=settings.initial_admin_username,
            email=settings.initial_admin_email,
            hashed_password=hash_password(settings.initial_admin_password),
            role="superadmin",
            is_active=True,
        )
        created = self.user_repo.create(default_user)
        logger.info(
            "Seeded initial superadmin account",
            extra={"username": settings.initial_admin_username},
        )
        if settings.initial_admin_password == DEFAULT_ADMIN_PASSWORD:
            logger.warning(
                "Initial superadmin uses the development default password; "
                "set INITIAL_ADMIN_PASSWORD or change it after first login."
            )
        return created
