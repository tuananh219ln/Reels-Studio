"""Where a "Tự viết" video's script came from (docs/decisions/2026-11-29-self-written-script.md).

Adds `videos.source_note`, "" for every video already there.

Revision ID: 0143
Revises: 0142
Create Date: 2026-11-29
"""

import sqlalchemy as sa
from alembic import op

revision = "0143"
down_revision = "0142"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("videos", sa.Column("source_note", sa.String(300), nullable=False, server_default=""))


def downgrade() -> None:
    op.drop_column("videos", "source_note")
