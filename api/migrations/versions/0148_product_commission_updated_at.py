"""When an affiliate product's price and rates were last written or confirmed
(docs/decisions/2026-11-30-commission-figures-age.md).

Adds `affiliate_products.commission_updated_at`. A product already there takes the day it was added: nothing newer is
known.

Revision ID: 0148
Revises: 0147
Create Date: 2026-11-30
"""

import sqlalchemy as sa
from alembic import op

revision = "0148"
down_revision = "0147"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("affiliate_products", sa.Column("commission_updated_at", sa.DateTime(timezone=True), nullable=True))
    op.execute("UPDATE affiliate_products SET commission_updated_at = created_at")
    op.alter_column("affiliate_products", "commission_updated_at", nullable=False, server_default=sa.func.now())


def downgrade() -> None:
    op.drop_column("affiliate_products", "commission_updated_at")
