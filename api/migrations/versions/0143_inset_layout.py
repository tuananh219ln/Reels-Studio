"""An inset photo laid out across the frame under the text (docs/decisions/2026-11-29-inset-full-width.md).

Adds the layout's columns to `scene_layers`, all null for every layer already there: those stay the square they were.

Revision ID: 0143
Revises: 0142
Create Date: 2026-11-29
"""

import sqlalchemy as sa
from alembic import op

revision = "0143"
down_revision = "0142"
branch_labels = None
depends_on = None

COLUMNS = (
    ("inset_layout", sa.String(8)),
    ("inset_width_pct", sa.Integer()),
    ("inset_gap_px", sa.Integer()),
    ("inset_fit", sa.String(16)),
    ("inset_crop_pct", sa.Float()),
    ("inset_top_px", sa.Integer()),
)


def upgrade() -> None:
    for name, kind in COLUMNS:
        op.add_column("scene_layers", sa.Column(name, kind))


def downgrade() -> None:
    for name, _ in reversed(COLUMNS):
        op.drop_column("scene_layers", name)
