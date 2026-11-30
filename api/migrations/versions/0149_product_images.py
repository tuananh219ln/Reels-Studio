"""The app's own copy of an affiliate product's picture (docs/decisions/2026-11-30-product-images.md).

Adds to `affiliate_products`: `image_key` (the stored copy), `image_from` (the link it was taken from),
`image_tried_url`, `image_tries`, `image_tried_at`, `image_error` and `image_updated_at`. Products already there have
no copy, so the worker fetches those with a link, a few a round.

Revision ID: 0149
Revises: 0148
Create Date: 2026-11-30
"""

import sqlalchemy as sa
from alembic import op

revision = "0149"
down_revision = "0148"
branch_labels = None
depends_on = None

TABLE = "affiliate_products"


def upgrade() -> None:
    op.add_column(TABLE, sa.Column("image_key", sa.String(100), nullable=True))
    op.add_column(TABLE, sa.Column("image_from", sa.Text(), nullable=True))
    op.add_column(TABLE, sa.Column("image_tried_url", sa.Text(), nullable=True))
    op.add_column(TABLE, sa.Column("image_tries", sa.Integer(), nullable=False, server_default="0"))
    op.add_column(TABLE, sa.Column("image_tried_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(TABLE, sa.Column("image_error", sa.Text(), nullable=True))
    op.add_column(TABLE, sa.Column("image_updated_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    for name in (
        "image_updated_at",
        "image_error",
        "image_tried_at",
        "image_tries",
        "image_tried_url",
        "image_from",
        "image_key",
    ):
        op.drop_column(TABLE, name)
