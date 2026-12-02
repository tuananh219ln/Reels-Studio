"""A member's picture (docs/decisions/2026-12-02-member-avatar.md).

The key of the small square copy kept in storage; null shows the initial as before. `assistant_avatar_key` is the
picture of the member's own Muse assistant.

Revision ID: 0158
Revises: 0157
Create Date: 2026-12-02
"""

import sqlalchemy as sa
from alembic import op

revision = "0158"
down_revision = "0157"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("avatar_key", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("assistant_avatar_key", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "assistant_avatar_key")
    op.drop_column("users", "avatar_key")
