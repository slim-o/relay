"""paypal checkout sessions

Revision ID: 0007_paypal_checkout_sessions
Revises: 0006_paypal
Create Date: 2026-06-09

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0007_paypal_checkout_sessions"
down_revision = "0006_paypal"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "paypal_checkout_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("discord_user_id", sa.BigInteger(), nullable=False),
        sa.Column("guild_id", sa.BigInteger(), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("paypal_plan_id", sa.String(length=200), nullable=False),
        sa.Column("paypal_subscription_id", sa.String(length=120), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organisation_id"], ["organisations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_paypal_checkout_sessions_id", "paypal_checkout_sessions", ["id"], unique=False)
    op.create_index(
        "ix_paypal_checkout_sessions_organisation_id",
        "paypal_checkout_sessions",
        ["organisation_id"],
        unique=False,
    )
    op.create_index("ix_paypal_checkout_sessions_discord_user_id", "paypal_checkout_sessions", ["discord_user_id"], unique=False)
    op.create_index("ix_paypal_checkout_sessions_guild_id", "paypal_checkout_sessions", ["guild_id"], unique=False)
    op.create_index("ix_paypal_checkout_sessions_product_id", "paypal_checkout_sessions", ["product_id"], unique=False)
    op.create_index("ix_paypal_checkout_sessions_paypal_plan_id", "paypal_checkout_sessions", ["paypal_plan_id"], unique=False)
    op.create_index(
        "ix_paypal_checkout_sessions_paypal_subscription_id",
        "paypal_checkout_sessions",
        ["paypal_subscription_id"],
        unique=False,
    )
    op.create_index("ix_paypal_checkout_sessions_status", "paypal_checkout_sessions", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_paypal_checkout_sessions_status", table_name="paypal_checkout_sessions")
    op.drop_index("ix_paypal_checkout_sessions_paypal_subscription_id", table_name="paypal_checkout_sessions")
    op.drop_index("ix_paypal_checkout_sessions_paypal_plan_id", table_name="paypal_checkout_sessions")
    op.drop_index("ix_paypal_checkout_sessions_product_id", table_name="paypal_checkout_sessions")
    op.drop_index("ix_paypal_checkout_sessions_guild_id", table_name="paypal_checkout_sessions")
    op.drop_index("ix_paypal_checkout_sessions_discord_user_id", table_name="paypal_checkout_sessions")
    op.drop_index("ix_paypal_checkout_sessions_organisation_id", table_name="paypal_checkout_sessions")
    op.drop_index("ix_paypal_checkout_sessions_id", table_name="paypal_checkout_sessions")
    op.drop_table("paypal_checkout_sessions")

