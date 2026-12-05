"""A video's kind and the data of a "Săn Sale" episode (docs/decisions/2026-12-05-sansale-video-kind.md).

`kind` is "chia-canh" for every video there is (made of scenes); a "sansale-buildpc" or "sansale-review" video is made
from one episode, kept in `sansale` with the fingerprint of the data its last render used.

Revision ID: 0161
Revises: 0160
Create Date: 2026-12-05
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0161"
down_revision = "0160"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("videos", sa.Column("kind", sa.String(20), nullable=False, server_default="chia-canh"))
    op.add_column("videos", sa.Column("sansale", postgresql.JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("videos", "sansale")
    op.drop_column("videos", "kind")
