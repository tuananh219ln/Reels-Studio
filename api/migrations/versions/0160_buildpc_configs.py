"""A "Cấu hình" of the Build PC series: one PC of eight parts, one episode a day (docs/decisions/2026-12-04-buildpc-config.md).

`buildpc_configs` is the PC (its name, platform, purpose, budget and the group of products it is chosen from);
`buildpc_slots` is its eight parts in the order the episodes come, each with the product chosen from the Shopee stock,
the reference price, and the episode (video) made from it.

Revision ID: 0160
Revises: 0159
Create Date: 2026-12-04
"""

import sqlalchemy as sa
from alembic import op

revision = "0160"
down_revision = "0159"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "buildpc_configs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("platform", sa.String(80), nullable=False, server_default=""),
        sa.Column("purpose", sa.String(80), nullable=False, server_default=""),
        sa.Column("budget", sa.Integer(), nullable=False),
        sa.Column("knowledge_topic_id", sa.Integer(), sa.ForeignKey("knowledge_topics.id"), nullable=False),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "buildpc_slots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("config_id", sa.Integer(), sa.ForeignKey("buildpc_configs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("part", sa.String(16), nullable=False),
        sa.Column("planned", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), sa.ForeignKey("affiliate_products.id", ondelete="SET NULL")),
        sa.Column("reference_price", sa.Integer()),
        sa.Column("video_id", sa.Integer(), sa.ForeignKey("videos.id", ondelete="SET NULL")),
        sa.UniqueConstraint("config_id", "position", name="uq_buildpc_slots_position"),
    )
    op.create_index("ix_buildpc_slots_config_id", "buildpc_slots", ["config_id"])


def downgrade() -> None:
    op.drop_index("ix_buildpc_slots_config_id", table_name="buildpc_slots")
    op.drop_table("buildpc_slots")
    op.drop_table("buildpc_configs")
