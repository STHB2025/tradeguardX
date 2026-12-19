"""Create synthetic demonstration records.

Revision ID: 0001_demo
Revises:
"""

from alembic import op
import sqlalchemy as sa

revision = "0001_demo"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "demo_trades",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("current_version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("current_version > 0", name="ck_demo_trade_version"),
    )
    op.create_table(
        "demo_trade_versions",
        sa.Column("trade_id", sa.Uuid(), sa.ForeignKey("demo_trades.id"), primary_key=True),
        sa.Column("version", sa.Integer(), primary_key=True),
        sa.Column("buyer", sa.String(160), nullable=False),
        sa.Column("supplier", sa.String(160), nullable=False),
        sa.Column("origin_country", sa.String(2), nullable=False),
        sa.Column("destination_country", sa.String(2), nullable=False),
        sa.Column("product", sa.String(160), nullable=False),
        sa.Column("hs_code", sa.String(6)),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("beneficiary_reference", sa.String(100)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("version > 0", name="ck_demo_version_number"),
        sa.CheckConstraint("amount > 0", name="ck_demo_amount_positive"),
    )
    op.create_table(
        "demo_preflights",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("trade_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("eligible", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["trade_id", "version"], ["demo_trade_versions.trade_id", "demo_trade_versions.version"]),
    )
    op.create_index("ix_demo_preflight_trade_version", "demo_preflights", ["trade_id", "version"])
    op.create_table(
        "demo_check_results",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("preflight_id", sa.Uuid(), sa.ForeignKey("demo_preflights.id"), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("explanation", sa.String(240), nullable=False),
        sa.UniqueConstraint("preflight_id", "name"),
    )
    op.create_index("ix_demo_check_results_preflight_id", "demo_check_results", ["preflight_id"])
    op.create_table(
        "demo_approvals",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("preflight_id", sa.Uuid(), sa.ForeignKey("demo_preflights.id"), nullable=False),
        sa.Column("decision", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("decision IN ('approved', 'rejected')", name="ck_demo_decision"),
    )
    op.create_index("ix_demo_approvals_preflight_id", "demo_approvals", ["preflight_id"])


def downgrade() -> None:
    op.drop_table("demo_approvals")
    op.drop_table("demo_check_results")
    op.drop_table("demo_preflights")
    op.drop_table("demo_trade_versions")
    op.drop_table("demo_trades")
