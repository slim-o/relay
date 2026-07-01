"""discord guild name

Revision ID: 0008_guild_name
Revises: 0007_paypal_checkout_sessions
Create Date: 2026-06-16

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0008_guild_name"
down_revision = "0007_paypal_checkout_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("discord_guild_connections", sa.Column("guild_name", sa.String(length=200), nullable=True))


def downgrade() -> None:
    op.drop_column("discord_guild_connections", "guild_name")

