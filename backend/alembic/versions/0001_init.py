"""init

Revision ID: 0001_init
Revises:
Create Date: 2026-05-27

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "organisations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_organisations_id", "organisations", ["id"], unique=False)
    op.create_index("ix_organisations_name", "organisations", ["name"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_organisations_name", table_name="organisations")
    op.drop_index("ix_organisations_id", table_name="organisations")
    op.drop_table("organisations")

