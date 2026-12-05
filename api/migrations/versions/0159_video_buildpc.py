"""The data of a "Săn Sale Build PC" episode (docs/decisions/2026-12-03-buildpc-video.md).

`videos.buildpc` holds the checked episode (buildpc.check_episode) of a video whose mode is "buildpc"; null for every
other video, so nothing saved before changes.

Revision ID: 0159
Revises: 0158
Create Date: 2026-12-03
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0159"
down_revision = "0158"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("videos", sa.Column("buildpc", postgresql.JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("videos", "buildpc")
