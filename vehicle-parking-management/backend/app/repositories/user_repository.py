"""
User repository: database operations for admin user accounts.

All database queries for the users table live here.
The service layer calls these methods instead of writing SQL directly.
"""

from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    """Data access for the users table."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: UUID) -> Optional[User]:
        """Find a user by their UUID."""
        return self.db.query(User).filter(User.id == user_id).first()

    def get_by_username(self, username: str) -> Optional[User]:
        """Find a user by username (case-sensitive)."""
        return self.db.query(User).filter(User.username == username).first()

    def get_by_email(self, email: str) -> Optional[User]:
        """Find a user by email."""
        return self.db.query(User).filter(User.email == email).first()

    def create(self, user: User) -> User:
        """Insert a new user and return it with the generated ID."""
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def exists_any(self) -> bool:
        """Check whether any users exist (for initial seed detection)."""
        return self.db.query(User.id).first() is not None
