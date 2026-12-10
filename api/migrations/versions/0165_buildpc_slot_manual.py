"""`buildpc_slots.manual_name`, `manual_price` and `manual_url`: a part whose product is typed in, not chosen from the stock
(docs/decisions/2026-12-08-buildpc-manual-product.md).

Revision ID: 0165
Revises: 0164
Create Date: 2026-12-08
"""

import sqlalchemy as sa
from alembic import op

revision = "0165"
down_revision = "0164"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("buildpc_slots", sa.Column("manual_name", sa.String(120), nullable=True))
    op.add_column("buildpc_slots", sa.Column("manual_price", sa.Integer(), nullable=True))
    op.add_column("buildpc_slots", sa.Column("manual_url", sa.String(500), nullable=True))


def downgrade() -> None:
    op.drop_column("buildpc_slots", "manual_url")
    op.drop_column("buildpc_slots", "manual_price")
    op.drop_column("buildpc_slots", "manual_name")
