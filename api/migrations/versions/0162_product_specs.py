"""`affiliate_products.specs`, the "Thông số linh kiện" of a PC part (product_specs.py,
docs/decisions/2026-12-07-product-specs.md), read from the name of every product already in the stock.

Revision ID: 0162
Revises: 0161
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from reels_api import product_specs

revision = "0162"
down_revision = "0161"
branch_labels = None
depends_on = None

TABLE = "affiliate_products"


def upgrade() -> None:
    op.add_column(TABLE, sa.Column("specs", postgresql.JSONB(), nullable=False, server_default="{}"))
    products = sa.table(
        TABLE, sa.column("id", sa.Integer), sa.column("name", sa.String), sa.column("specs", postgresql.JSONB)
    )
    connection = op.get_bind()
    for row in connection.execute(sa.select(products.c.id, products.c.name)).all():
        specs = product_specs.refreshed({}, row.name)
        if specs:
            connection.execute(products.update().where(products.c.id == row.id).values(specs=specs))


def downgrade() -> None:
    op.drop_column(TABLE, "specs")
