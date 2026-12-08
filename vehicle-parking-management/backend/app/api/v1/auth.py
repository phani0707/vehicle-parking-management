"""
Authentication routes: login, admin registration, and user profile.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_superadmin
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserProfile, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate an admin user and return a JWT access token."""
    auth_service = AuthService(db)
    user = auth_service.authenticate(data.username, data.password)
    token, expires_in = auth_service.create_token(user)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
    )


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_admin(
    data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_superadmin),
) -> UserResponse:
    """Register a new admin account (superadmin only)."""
    user = AuthService(db).register_admin(data, current_user)
    return UserResponse.model_validate(user)


@router.get("/me", response_model=UserProfile)
def get_profile(current_user: User = Depends(get_current_user)) -> UserProfile:
    """Return the authenticated user's profile."""
    return UserProfile.model_validate(current_user)
