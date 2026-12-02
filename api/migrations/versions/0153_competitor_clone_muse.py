"""Building a clone with Muse (docs/decisions/2026-12-02-clone-muse.md).

Adds to `competitor_clone_drafts` the topic group chosen, how the video is to be built and the prompt for Muse.

Revision ID: 0153
Revises: 0152
Create Date: 2026-12-02
"""

import sqlalchemy as sa
from alembic import op

revision = "0153"
down_revision = "0152"
branch_labels = None
depends_on = None

TABLE = "competitor_clone_drafts"
FK = "fk_competitor_clone_drafts_knowledge_topic_id_knowledge_topics"


def upgrade() -> None:
    op.add_column(TABLE, sa.Column("knowledge_topic_id", sa.Integer(), nullable=True))
    op.create_foreign_key(FK, TABLE, "knowledge_topics", ["knowledge_topic_id"], ["id"], ondelete="SET NULL")
    op.add_column(TABLE, sa.Column("build", sa.String(10), server_default="studio", nullable=False))
    op.add_column(TABLE, sa.Column("muse_prompt", sa.Text(), server_default="", nullable=False))


def downgrade() -> None:
    op.drop_column(TABLE, "muse_prompt")
    op.drop_column(TABLE, "build")
    op.drop_constraint(FK, TABLE, type_="foreignkey")
    op.drop_column(TABLE, "knowledge_topic_id")
