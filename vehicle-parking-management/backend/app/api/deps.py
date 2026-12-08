"""
FastAPI dependency injection utilities: database sessions and auth guards.
"""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenException
from app.database.session import get_db
from app.models.user import User
from app.services.auth_service import AuthService

security_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate the Bearer JWT token and return the authenticated User."""
    return AuthService(db).get_current_user(credentials.credentials)


def require_superadmin(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the authenticated user has the 'superadmin' role."""
    if current_user.role != "superadmin":
        raise ForbiddenException("Superadmin privileges are required for this action.")
    return current_user
