"""`buildpc_slots.variant`: which one a part is, where its product's link sells several
(docs/decisions/2026-12-07-buildpc-compat.md).

Revision ID: 0163
Revises: 0162
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from alembic import op

revision = "0163"
down_revision = "0162"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("buildpc_slots", sa.Column("variant", sa.String(60), nullable=True))


def downgrade() -> None:
    op.drop_column("buildpc_slots", "variant")
