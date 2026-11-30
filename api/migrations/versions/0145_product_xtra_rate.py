"""A Shopee product's "Xtra" rate (docs/decisions/2026-11-30-shopee-commission-cap.md).

Adds `affiliate_products.xtra_rate`, the part of `commission_rate` the shop pays as Xtra. NULL for every product already
there: nobody has said it yet.

Revision ID: 0145
Revises: 0144
Create Date: 2026-11-30
"""

import sqlalchemy as sa
from alembic import op

revision = "0145"
down_revision = "0144"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("affiliate_products", sa.Column("xtra_rate", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("affiliate_products", "xtra_rate")
