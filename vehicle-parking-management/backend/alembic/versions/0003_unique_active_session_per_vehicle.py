"""Allow at most one active parking session per vehicle.

Revision ID: 0003_unique_active_session
Revises: 0002_add_upi_payment_fields
Create Date: 2026-12-12 12:00:00.000000

Before upgrading, make sure no vehicle has two sessions with status 'active';
otherwise creating the index fails. This query lists any duplicates:

    SELECT vehicle_id, count(*) FROM parking_sessions
    WHERE status = 'active' GROUP BY vehicle_id HAVING count(*) > 1;
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003_unique_active_session"
down_revision: Union[str, None] = "0002_add_upi_payment_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "uq_parking_sessions_active_vehicle",
        "parking_sessions",
        ["vehicle_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
        sqlite_where=sa.text("status = 'active'"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_parking_sessions_active_vehicle",
        table_name="parking_sessions",
    )
