"""discord oauth users and tokens

Revision ID: 0004_discord_oauth
Revises: 0003_products_roles
Create Date: 2026-06-02

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_discord_oauth"
down_revision = "0003_products_roles"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "discord_users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("discord_user_id", sa.BigInteger(), nullable=False),
        sa.Column("username", sa.String(length=200), nullable=False),
        sa.Column("global_name", sa.String(length=200), nullable=True),
        sa.Column("avatar", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_discord_users_id", "discord_users", ["id"], unique=False)
    op.create_index("ux_discord_users_discord_user_id", "discord_users", ["discord_user_id"], unique=True)

    op.create_table(
        "discord_oauth_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("access_token", sa.String(length=5000), nullable=False),
        sa.Column("refresh_token", sa.String(length=5000), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("scope", sa.String(length=500), nullable=True),
        sa.Column("token_type", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["discord_users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_discord_oauth_tokens_id", "discord_oauth_tokens", ["id"], unique=False)
    op.create_index("ix_discord_oauth_tokens_user_id", "discord_oauth_tokens", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_discord_oauth_tokens_user_id", table_name="discord_oauth_tokens")
    op.drop_index("ix_discord_oauth_tokens_id", table_name="discord_oauth_tokens")
    op.drop_table("discord_oauth_tokens")

    op.drop_index("ux_discord_users_discord_user_id", table_name="discord_users")
    op.drop_index("ix_discord_users_id", table_name="discord_users")
    op.drop_table("discord_users")

