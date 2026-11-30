"""The article kind "Sản phẩm" (docs/decisions/2026-11-30-content-from-products.md).

`articles.kind` may be `san_pham`. Going back turns those articles into "Kiến thức ngắn".

Revision ID: 0147
Revises: 0146
Create Date: 2026-11-30
"""

from alembic import op

revision = "0147"
down_revision = "0146"
branch_labels = None
depends_on = None

OLD = "'kien_thuc', 'meo', 'cau_hoi', 'canh_bao', 'tra_loi_binh_luan', 'checklist'"


def _allow(kinds: str) -> None:
    op.drop_constraint(op.f("ck_articles_kind"), "articles", type_="check")
    op.create_check_constraint(op.f("ck_articles_kind"), "articles", f"kind IN ({kinds})")


def upgrade() -> None:
    _allow(f"{OLD}, 'san_pham'")


def downgrade() -> None:
    op.execute("UPDATE articles SET kind = 'kien_thuc' WHERE kind = 'san_pham'")
    _allow(OLD)
