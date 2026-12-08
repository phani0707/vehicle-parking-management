"""Initial schema for Vehicle Parking Management System.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-20 19:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("username", sa.String(length=50), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(op.f("ix_users_username"), "users", ["username"], unique=True)
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.create_table(
        "vehicles",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("registration_number", sa.String(length=20), nullable=False),
        sa.Column("vehicle_type", sa.String(length=10), nullable=False),
        sa.Column("owner_name", sa.String(length=100), nullable=False),
        sa.Column("owner_phone", sa.String(length=20), nullable=False),
        sa.Column("owner_email", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        op.f("ix_vehicles_registration_number"),
        "vehicles",
        ["registration_number"],
        unique=True,
    )

    op.create_table(
        "parking_slots",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slot_number", sa.String(length=10), nullable=False),
        sa.Column("slot_type", sa.String(length=10), nullable=False),
        sa.Column("floor", sa.String(length=10), nullable=False),
        sa.Column("status", sa.String(length=15), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        op.f("ix_parking_slots_slot_number"),
        "parking_slots",
        ["slot_number"],
        unique=True,
    )
    op.create_index(
        op.f("ix_parking_slots_status"), "parking_slots", ["status"], unique=False
    )

    op.create_table(
        "parking_sessions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "vehicle_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("vehicles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "slot_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("parking_slots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("entry_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("exit_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fee_amount", sa.Float(), nullable=True),
        sa.Column("fee_currency", sa.String(length=5), nullable=False),
        sa.Column("status", sa.String(length=15), nullable=False),
        sa.Column("payment_status", sa.String(length=15), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        op.f("ix_parking_sessions_vehicle_id"),
        "parking_sessions",
        ["vehicle_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_parking_sessions_slot_id"),
        "parking_sessions",
        ["slot_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_parking_sessions_status"),
        "parking_sessions",
        ["status"],
        unique=False,
    )

    op.create_table(
        "parking_tickets",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "session_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("parking_sessions.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("ticket_number", sa.String(length=30), nullable=False),
        sa.Column("qr_code_data", sa.Text(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        op.f("ix_parking_tickets_ticket_number"),
        "parking_tickets",
        ["ticket_number"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_parking_tickets_ticket_number"), table_name="parking_tickets")
    op.drop_table("parking_tickets")
    op.drop_index(op.f("ix_parking_sessions_status"), table_name="parking_sessions")
    op.drop_index(op.f("ix_parking_sessions_slot_id"), table_name="parking_sessions")
    op.drop_index(op.f("ix_parking_sessions_vehicle_id"), table_name="parking_sessions")
    op.drop_table("parking_sessions")
    op.drop_index(op.f("ix_parking_slots_status"), table_name="parking_slots")
    op.drop_index(op.f("ix_parking_slots_slot_number"), table_name="parking_slots")
    op.drop_table("parking_slots")
    op.drop_index(op.f("ix_vehicles_registration_number"), table_name="vehicles")
    op.drop_table("vehicles")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_index(op.f("ix_users_username"), table_name="users")
    op.drop_table("users")
