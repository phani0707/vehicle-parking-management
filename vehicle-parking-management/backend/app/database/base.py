"""
SQLAlchemy declarative base.

All ORM models inherit from this Base so that Alembic and
the engine can discover every table automatically.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""

    pass
