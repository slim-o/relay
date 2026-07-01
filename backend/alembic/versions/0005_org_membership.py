"""organisation membership

Revision ID: 0005_org_membership
Revises: 0004_discord_oauth
Create Date: 2026-06-03

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0005_org_membership"
down_revision = "0004_discord_oauth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "organisation_members",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organisation_id"], ["organisations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["discord_users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_organisation_members_id", "organisation_members", ["id"], unique=False)
    op.create_index(
        "ix_organisation_members_organisation_id",
        "organisation_members",
        ["organisation_id"],
        unique=False,
    )
    op.create_index("ix_organisation_members_user_id", "organisation_members", ["user_id"], unique=False)
    op.create_index("ix_organisation_members_role", "organisation_members", ["role"], unique=False)
    op.create_index(
        "ux_organisation_members_org_user",
        "organisation_members",
        ["organisation_id", "user_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ux_organisation_members_org_user", table_name="organisation_members")
    op.drop_index("ix_organisation_members_role", table_name="organisation_members")
    op.drop_index("ix_organisation_members_user_id", table_name="organisation_members")
    op.drop_index("ix_organisation_members_organisation_id", table_name="organisation_members")
    op.drop_index("ix_organisation_members_id", table_name="organisation_members")
    op.drop_table("organisation_members")

