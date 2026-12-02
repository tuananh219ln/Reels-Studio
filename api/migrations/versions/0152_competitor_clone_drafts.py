""" "Lưu nháp" in "Clone video" (docs/decisions/2026-12-01-clone-draft-and-title.md).

Adds the table `competitor_clone_drafts`, one saved title, script and transcript per video of a competitor.

Revision ID: 0152
Revises: 0151
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op

revision = "0152"
down_revision = "0151"
branch_labels = None
depends_on = None

TABLE = "competitor_clone_drafts"


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "competitor_id",
            sa.Integer(),
            sa.ForeignKey(
                "competitors.id", ondelete="CASCADE", name="fk_competitor_clone_drafts_competitor_id_competitors"
            ),
            nullable=False,
        ),
        sa.Column("fb_video_id", sa.String(40), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("script", sa.Text(), nullable=False),
        sa.Column("transcript", sa.Text(), server_default="", nullable=False),
        sa.Column(
            "saved_by_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL", name="fk_competitor_clone_drafts_saved_by_id_users"),
            nullable=True,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_competitor_clone_drafts"),
        sa.UniqueConstraint("competitor_id", "fb_video_id", name="uq_competitor_clone_drafts_video"),
    )


def downgrade() -> None:
    op.drop_table(TABLE)
