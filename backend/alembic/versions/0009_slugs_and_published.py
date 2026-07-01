"""org/product slugs and product published flag

Revision ID: 0009_slugs_and_published
Revises: 0008_guild_name
Create Date: 2026-06-16

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0009_slugs_and_published"
down_revision = "0008_guild_name"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Organisations: add slug (backfill with stable unique value), then enforce NOT NULL + unique index.
    op.add_column("organisations", sa.Column("slug", sa.String(length=80), nullable=True))
    op.execute(
        "UPDATE organisations SET slug = 'org-' || substr(replace(id::text, '-', ''), 1, 12) WHERE slug IS NULL"
    )
    op.alter_column("organisations", "slug", nullable=False)
    op.create_index("ux_organisations_slug", "organisations", ["slug"], unique=True)
    op.create_index("ix_organisations_slug", "organisations", ["slug"], unique=False)

    # Products: add slug + published.
    op.add_column("products", sa.Column("slug", sa.String(length=80), nullable=True))
    op.add_column("products", sa.Column("published", sa.Boolean(), nullable=False, server_default=sa.text("true")))
    op.execute("UPDATE products SET slug = 'prod-' || substr(replace(id::text, '-', ''), 1, 12) WHERE slug IS NULL")
    op.alter_column("products", "slug", nullable=False)
    op.create_index("ix_products_slug", "products", ["slug"], unique=False)
    op.create_index("ix_products_published", "products", ["published"], unique=False)
    op.create_index(
        "ux_products_org_slug",
        "products",
        ["organisation_id", "slug"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ux_products_org_slug", table_name="products")
    op.drop_index("ix_products_published", table_name="products")
    op.drop_index("ix_products_slug", table_name="products")
    op.drop_column("products", "published")
    op.drop_column("products", "slug")

    op.drop_index("ix_organisations_slug", table_name="organisations")
    op.drop_index("ux_organisations_slug", table_name="organisations")
    op.drop_column("organisations", "slug")

