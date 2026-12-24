"""Add synthetic transaction feed and Beacon seen-alert records.

Revision ID: 0002_beacon
Revises: 0001_demo
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_beacon"
down_revision = "0001_demo"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "beacon_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("provider", sa.String(40), nullable=False),
        sa.Column("provider_event_ref", sa.String(120), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("transaction_type", sa.String(40), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("description", sa.String(160)),
        sa.Column("source_environment", sa.String(16), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("provider", "provider_event_ref", name="uq_beacon_provider_event"),
        sa.CheckConstraint("source_environment IN ('synthetic', 'sandbox')", name="ck_beacon_source"),
    )
    op.create_index("ix_beacon_events_occurred_at", "beacon_events", ["occurred_at"])
    op.create_table(
        "beacon_poll_state",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("provider_available", sa.Boolean(), nullable=False),
        sa.Column("refreshed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_as_of", sa.DateTime(timezone=True)),
        sa.Column("latest_event_id", sa.Uuid(), sa.ForeignKey("beacon_events.id")),
        sa.CheckConstraint("id = 1", name="ck_beacon_single_poll_state"),
    )
    op.create_table(
        "beacon_acknowledgements",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("event_id", sa.Uuid(), sa.ForeignKey("beacon_events.id"), nullable=False),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("event_id", name="uq_beacon_ack_event"),
    )


def downgrade() -> None:
    op.drop_table("beacon_acknowledgements")
    op.drop_table("beacon_poll_state")
    op.drop_index("ix_beacon_events_occurred_at", table_name="beacon_events")
    op.drop_table("beacon_events")
