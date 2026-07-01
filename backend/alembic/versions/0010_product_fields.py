"""product fields (cover/description/price/faqs)

Revision ID: 0010_product_fields
Revises: 0009_slugs_and_published
Create Date: 2026-06-30

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0010_product_fields"
down_revision = "0009_slugs_and_published"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("cover_image_url", sa.String(length=2000), nullable=True))
    op.add_column("products", sa.Column("description", sa.String(length=10000), nullable=True))
    op.add_column("products", sa.Column("price_amount", sa.Numeric(10, 2), nullable=True))
    op.add_column("products", sa.Column("price_currency", sa.String(length=3), nullable=True))
    op.add_column("products", sa.Column("billing_interval_unit", sa.String(length=20), nullable=True))
    op.add_column("products", sa.Column("billing_interval_count", sa.Integer(), nullable=True))
    op.add_column("products", sa.Column("faqs", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json")))


def downgrade() -> None:
    op.drop_column("products", "faqs")
    op.drop_column("products", "billing_interval_count")
    op.drop_column("products", "billing_interval_unit")
    op.drop_column("products", "price_currency")
    op.drop_column("products", "price_amount")
    op.drop_column("products", "description")
    op.drop_column("products", "cover_image_url")

