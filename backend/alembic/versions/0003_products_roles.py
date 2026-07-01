"""products and discord role mappings

Revision ID: 0003_products_roles
Revises: 2f6880751dfc
Create Date: 2026-06-02

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_products_roles"
down_revision = "2f6880751dfc"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("external_ref", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organisation_id"], ["organisations.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_products_id", "products", ["id"], unique=False)
    op.create_index("ix_products_organisation_id", "products", ["organisation_id"], unique=False)
    op.create_index("ix_products_name", "products", ["name"], unique=False)
    op.create_index("ix_products_external_ref", "products", ["external_ref"], unique=False)

    op.create_table(
        "discord_role_mappings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("guild_id", sa.BigInteger(), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role_id", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organisation_id"], ["organisations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_discord_role_mappings_id", "discord_role_mappings", ["id"], unique=False)
    op.create_index(
        "ix_discord_role_mappings_organisation_id",
        "discord_role_mappings",
        ["organisation_id"],
        unique=False,
    )
    op.create_index("ix_discord_role_mappings_guild_id", "discord_role_mappings", ["guild_id"], unique=False)
    op.create_index("ix_discord_role_mappings_product_id", "discord_role_mappings", ["product_id"], unique=False)
    op.create_index("ix_discord_role_mappings_role_id", "discord_role_mappings", ["role_id"], unique=False)
    op.create_index(
        "ux_discord_role_mappings_org_guild_product",
        "discord_role_mappings",
        ["organisation_id", "guild_id", "product_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ux_discord_role_mappings_org_guild_product", table_name="discord_role_mappings")
    op.drop_index("ix_discord_role_mappings_role_id", table_name="discord_role_mappings")
    op.drop_index("ix_discord_role_mappings_product_id", table_name="discord_role_mappings")
    op.drop_index("ix_discord_role_mappings_guild_id", table_name="discord_role_mappings")
    op.drop_index("ix_discord_role_mappings_organisation_id", table_name="discord_role_mappings")
    op.drop_index("ix_discord_role_mappings_id", table_name="discord_role_mappings")
    op.drop_table("discord_role_mappings")

    op.drop_index("ix_products_external_ref", table_name="products")
    op.drop_index("ix_products_name", table_name="products")
    op.drop_index("ix_products_organisation_id", table_name="products")
    op.drop_index("ix_products_id", table_name="products")
    op.drop_table("products")
