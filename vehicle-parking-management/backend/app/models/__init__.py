"""
Database models package.

Importing from this module gives access to all ORM models and the Base.
Alembic and the application entry point import from here to ensure
all tables are registered with the metadata.
"""

from app.database.base import Base  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.vehicle import Vehicle  # noqa: F401
from app.models.parking_slot import ParkingSlot  # noqa: F401
from app.models.parking_session import ParkingSession  # noqa: F401
from app.models.parking_ticket import ParkingTicket  # noqa: F401
