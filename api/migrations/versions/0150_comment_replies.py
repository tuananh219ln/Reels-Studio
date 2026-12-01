"""Replying to visitors' comments (docs/decisions/2026-12-01-comment-reply-mcp.md).

Adds `page_comments.replied_by` (what sent the app's reply) and the table `comment_reply_log`, one row per call to
reply. The reply itself goes in the columns `page_comments` already has.

Revision ID: 0150
Revises: 0149
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op

revision = "0150"
down_revision = "0149"
branch_labels = None
depends_on = None

TABLE = "comment_reply_log"


def upgrade() -> None:
    op.add_column("page_comments", sa.Column("replied_by", sa.String(120), nullable=True))
    op.create_table(
        TABLE,
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("comment_id", sa.Integer(), nullable=False),
        sa.Column(
            "fanpage_id",
            sa.Integer(),
            sa.ForeignKey("fanpages.id", ondelete="SET NULL", name="fk_comment_reply_log_fanpage_id_fanpages"),
            nullable=True,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE", name="fk_comment_reply_log_user_id_users"),
            nullable=False,
        ),
        sa.Column("app", sa.String(80), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("attempted", sa.Boolean(), nullable=False),
        sa.Column("facebook_code", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_comment_reply_log"),
    )
    op.create_index("ix_comment_reply_log_comment_id", TABLE, ["comment_id"])
    op.create_index("ix_comment_reply_log_fanpage_id_created_at", TABLE, ["fanpage_id", "created_at"])


def downgrade() -> None:
    op.drop_table(TABLE)
    op.drop_column("page_comments", "replied_by")
