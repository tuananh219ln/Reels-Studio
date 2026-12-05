"""A name for each MCP connection and when it was last used (docs/decisions/2026-12-02-mcp-connection-labels.md).

Revision ID: 0155
Revises: 0154
Create Date: 2026-12-02
"""

import sqlalchemy as sa
from alembic import op

revision = "0155"
down_revision = "0154"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("mcp_authorizations", sa.Column("label", sa.String(60), server_default="", nullable=False))
    op.add_column("mcp_connections", sa.Column("label", sa.String(60), server_default="", nullable=False))
    op.add_column("mcp_connections", sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("mcp_connections", "last_used_at")
    op.drop_column("mcp_connections", "label")
    op.drop_column("mcp_authorizations", "label")
