"""Department seats (docs/decisions/2026-12-02-muse-org-chart.md).

The chairs the department chart draws; the director sets how many, five at first.

Revision ID: 0157
Revises: 0156
Create Date: 2026-12-02
"""

import sqlalchemy as sa
from alembic import op

revision = "0157"
down_revision = "0156"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("departments", sa.Column("seats", sa.Integer(), server_default="5", nullable=False))


def downgrade() -> None:
    op.drop_column("departments", "seats")
