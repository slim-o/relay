"""paypal config + webhook events

Revision ID: 0006_paypal
Revises: 0005_org_membership
Create Date: 2026-06-04

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0006_paypal"
down_revision = "0005_org_membership"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "paypal_configs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("environment", sa.String(length=20), nullable=False),
        sa.Column("client_id", sa.String(length=300), nullable=False),
        sa.Column("client_secret", sa.String(length=300), nullable=False),
        sa.Column("webhook_id", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organisation_id"], ["organisations.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_paypal_configs_id", "paypal_configs", ["id"], unique=False)
    op.create_index("ux_paypal_configs_organisation_id", "paypal_configs", ["organisation_id"], unique=True)

    op.create_table(
        "paypal_webhook_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("paypal_event_id", sa.String(length=120), nullable=True),
        sa.Column("event_type", sa.String(length=200), nullable=False),
        sa.Column("resource_type", sa.String(length=120), nullable=True),
        sa.Column("summary", sa.String(length=500), nullable=True),
        sa.Column("verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("verification_status", sa.String(length=50), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organisation_id"], ["organisations.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_paypal_webhook_events_id", "paypal_webhook_events", ["id"], unique=False)
    op.create_index(
        "ix_paypal_webhook_events_organisation_id",
        "paypal_webhook_events",
        ["organisation_id"],
        unique=False,
    )
    op.create_index("ix_paypal_webhook_events_paypal_event_id", "paypal_webhook_events", ["paypal_event_id"], unique=False)
    op.create_index("ix_paypal_webhook_events_event_type", "paypal_webhook_events", ["event_type"], unique=False)
    op.create_index("ix_paypal_webhook_events_verified", "paypal_webhook_events", ["verified"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_paypal_webhook_events_verified", table_name="paypal_webhook_events")
    op.drop_index("ix_paypal_webhook_events_event_type", table_name="paypal_webhook_events")
    op.drop_index("ix_paypal_webhook_events_paypal_event_id", table_name="paypal_webhook_events")
    op.drop_index("ix_paypal_webhook_events_organisation_id", table_name="paypal_webhook_events")
    op.drop_index("ix_paypal_webhook_events_id", table_name="paypal_webhook_events")
    op.drop_table("paypal_webhook_events")

    op.drop_index("ux_paypal_configs_organisation_id", table_name="paypal_configs")
    op.drop_index("ix_paypal_configs_id", table_name="paypal_configs")
    op.drop_table("paypal_configs")

