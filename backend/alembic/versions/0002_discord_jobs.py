"""discord connections and jobs

Revision ID: 0002_discord_jobs
Revises: 0001_init
Create Date: 2026-05-29

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_discord_jobs"
down_revision = "0001_init"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "discord_guild_connections",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("guild_id", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organisation_id"], ["organisations.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_discord_guild_connections_id", "discord_guild_connections", ["id"], unique=False)
    op.create_index(
        "ix_discord_guild_connections_organisation_id",
        "discord_guild_connections",
        ["organisation_id"],
        unique=False,
    )
    op.create_index("ix_discord_guild_connections_guild_id", "discord_guild_connections", ["guild_id"], unique=False)
    op.create_index(
        "ux_discord_guild_connections_org_guild",
        "discord_guild_connections",
        ["organisation_id", "guild_id"],
        unique=True,
    )

    op.create_table(
        "discord_role_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("guild_id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("role_id", sa.BigInteger(), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("run_after", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organisation_id"], ["organisations.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_discord_role_jobs_id", "discord_role_jobs", ["id"], unique=False)
    op.create_index("ix_discord_role_jobs_organisation_id", "discord_role_jobs", ["organisation_id"], unique=False)
    op.create_index("ix_discord_role_jobs_guild_id", "discord_role_jobs", ["guild_id"], unique=False)
    op.create_index("ix_discord_role_jobs_user_id", "discord_role_jobs", ["user_id"], unique=False)
    op.create_index("ix_discord_role_jobs_role_id", "discord_role_jobs", ["role_id"], unique=False)
    op.create_index("ix_discord_role_jobs_action", "discord_role_jobs", ["action"], unique=False)
    op.create_index("ix_discord_role_jobs_status", "discord_role_jobs", ["status"], unique=False)
    op.create_index("ix_discord_role_jobs_run_after", "discord_role_jobs", ["run_after"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_discord_role_jobs_run_after", table_name="discord_role_jobs")
    op.drop_index("ix_discord_role_jobs_status", table_name="discord_role_jobs")
    op.drop_index("ix_discord_role_jobs_action", table_name="discord_role_jobs")
    op.drop_index("ix_discord_role_jobs_role_id", table_name="discord_role_jobs")
    op.drop_index("ix_discord_role_jobs_user_id", table_name="discord_role_jobs")
    op.drop_index("ix_discord_role_jobs_guild_id", table_name="discord_role_jobs")
    op.drop_index("ix_discord_role_jobs_organisation_id", table_name="discord_role_jobs")
    op.drop_index("ix_discord_role_jobs_id", table_name="discord_role_jobs")
    op.drop_table("discord_role_jobs")

    op.drop_index("ux_discord_guild_connections_org_guild", table_name="discord_guild_connections")
    op.drop_index("ix_discord_guild_connections_guild_id", table_name="discord_guild_connections")
    op.drop_index("ix_discord_guild_connections_organisation_id", table_name="discord_guild_connections")
    op.drop_index("ix_discord_guild_connections_id", table_name="discord_guild_connections")
    op.drop_table("discord_guild_connections")
