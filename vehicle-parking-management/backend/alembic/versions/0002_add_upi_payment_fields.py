"""Add UPI payment reference and QR fields to parking_sessions.

Revision ID: 0002_add_upi_payment_fields
Revises: 0001_initial_schema
Create Date: 2026-12-09 11:20:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_add_upi_payment_fields"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "parking_sessions",
        sa.Column("payment_reference", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "parking_sessions",
        sa.Column("upi_qr_data", sa.Text(), nullable=True),
    )
    op.create_index(
        op.f("ix_parking_sessions_payment_reference"),
        "parking_sessions",
        ["payment_reference"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_parking_sessions_payment_reference"),
        table_name="parking_sessions",
    )
    op.drop_column("parking_sessions", "upi_qr_data")
    op.drop_column("parking_sessions", "payment_reference")
