""" "Đánh dấu đã làm" on a competitor's video (docs/decisions/2026-12-01-competitor-done-marks.md).

Adds the table `competitor_video_marks`, one row per marked video of a competitor, by Facebook's video id.

Revision ID: 0151
Revises: 0150
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op

revision = "0151"
down_revision = "0150"
branch_labels = None
depends_on = None

TABLE = "competitor_video_marks"


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "competitor_id",
            sa.Integer(),
            sa.ForeignKey(
                "competitors.id", ondelete="CASCADE", name="fk_competitor_video_marks_competitor_id_competitors"
            ),
            nullable=False,
        ),
        sa.Column("fb_video_id", sa.String(40), nullable=False),
        sa.Column(
            "created_by_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL", name="fk_competitor_video_marks_created_by_id_users"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_competitor_video_marks"),
        sa.UniqueConstraint("competitor_id", "fb_video_id", name="uq_competitor_video_marks_video"),
    )


def downgrade() -> None:
    op.drop_table(TABLE)
