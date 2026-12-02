"""Departments (docs/decisions/2026-12-02-departments.md).

A `departments` table, the department a member works in and the director flag on `users`.

Revision ID: 0154
Revises: 0153
Create Date: 2026-12-02
"""

import sqlalchemy as sa
from alembic import op

revision = "0154"
down_revision = "0153"
branch_labels = None
depends_on = None

FK = "fk_users_department_id_departments"


def upgrade() -> None:
    op.create_table(
        "departments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.add_column("users", sa.Column("is_director", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column("users", sa.Column("department_id", sa.Integer(), nullable=True))
    op.create_foreign_key(FK, "users", "departments", ["department_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_users_department_id", "users", ["department_id"])


def downgrade() -> None:
    op.drop_index("ix_users_department_id", table_name="users")
    op.drop_constraint(FK, "users", type_="foreignkey")
    op.drop_column("users", "department_id")
    op.drop_column("users", "is_director")
    op.drop_table("departments")
