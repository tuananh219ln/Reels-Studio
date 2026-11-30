"""Products read from a member's Google Sheet (docs/decisions/2026-11-30-sheet-sync.md).

Adds to `affiliate_products` the sheet's columns (`sub_id1`, `sub_id2`, `note`, `hook`, `benefits`) and `pending_link`,
all empty for the products already there; a code is unique in one member's stock. New table `sheet_connections`.

Revision ID: 0146
Revises: 0145
Create Date: 2026-11-30
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0146"
down_revision = "0145"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("affiliate_products", sa.Column("sub_id1", sa.String(50), nullable=True))
    op.add_column("affiliate_products", sa.Column("sub_id2", sa.String(50), nullable=True))
    op.add_column("affiliate_products", sa.Column("note", sa.Text(), nullable=False, server_default=""))
    op.add_column("affiliate_products", sa.Column("hook", sa.Text(), nullable=False, server_default=""))
    op.add_column("affiliate_products", sa.Column("benefits", postgresql.JSONB(), nullable=False, server_default="[]"))
    op.add_column("affiliate_products", sa.Column("pending_link", postgresql.JSONB(), nullable=True))
    op.create_index(
        "uq_affiliate_products_sub_id2",
        "affiliate_products",
        ["created_by_id", "sub_id2"],
        unique=True,
        postgresql_where=sa.text("sub_id2 IS NOT NULL"),
    )
    op.create_table(
        "sheet_connections",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("spreadsheet_id", sa.String(120), nullable=False),
        sa.Column("tab", sa.String(100), nullable=False),
        sa.Column(
            "knowledge_topic_id", sa.Integer(), sa.ForeignKey("knowledge_topics.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("tried_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("result", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("owner_id", name="uq_sheet_connections_owner_id"),
        sa.UniqueConstraint("spreadsheet_id", name="uq_sheet_connections_spreadsheet_id"),
    )


def downgrade() -> None:
    op.drop_table("sheet_connections")
    op.drop_index("uq_affiliate_products_sub_id2", table_name="affiliate_products")
    for column in ("pending_link", "benefits", "hook", "note", "sub_id2", "sub_id1"):
        op.drop_column("affiliate_products", column)
