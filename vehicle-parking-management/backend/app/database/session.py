"""
Database engine and session management.

Creates a SQLAlchemy engine with connection pooling and provides
a dependency-injection-ready session generator for FastAPI routes.
"""

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings


def _build_engine():
    """Build a SQLAlchemy engine with connection pooling.

    Pool settings are read from environment configuration so they can
    be tuned per deployment (e.g. larger pool on EKS, smaller locally).
    """
    settings = get_settings()
    if settings.database_url.startswith("sqlite"):
        kwargs = {
            "connect_args": {"check_same_thread": False},
            "echo": settings.debug,
        }
        if settings.database_url in ("sqlite://", "sqlite:///:memory:"):
            kwargs["poolclass"] = StaticPool
        return create_engine(settings.database_url, **kwargs)
    return create_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_timeout=settings.db_pool_timeout,
        pool_recycle=settings.db_pool_recycle,
        pool_pre_ping=True,  # verify connections before use
        echo=settings.debug,  # log SQL only in debug mode
    )


engine = _build_engine()

# SessionLocal is a factory; calling it creates a new database session.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides a database session.

    Usage in a route:
        @router.get("/items")
        def list_items(db: Session = Depends(get_db)):
            ...

    The session is automatically closed when the request finishes,
    even if an exception occurs.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
