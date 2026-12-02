"""The table of Affiliate › Sản phẩm, a page at a time: which products the filters match, their order, and the figures
over the tabs, counted on everything that matches and not only on the page
(docs/decisions/2026-11-30-product-table-pages.md).

The team's list is some thousands of rows at most, so it is read once and narrowed here, where the approval rules live
(affiliate.py), rather than written a second time in SQL."""

from collections import Counter
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from . import affiliate, product_content
from .models import AffiliateProduct

# The table's tabs: drafts short on stars, sales or a price, drafts ready for a member to approve, approved.
Stage = Literal["need_info", "pending", "approved"]
Status = Literal["all", "need_info", "pending", "approved"]
Sort = Literal["commission_desc", "commission_asc", "sold_desc", "rating_desc", "created_desc", "updated_desc"]
PAGE_SIZES = (5, 10, 20, 50, 100)
DEFAULT_PAGE_SIZE = 20


class Filters(BaseModel):
    """The table's filters, as its address holds them and as an action on "everything that matches" sends them."""

    topic_id: int | None = None
    q: str | None = None
    platform: str | None = None
    # "Kho của": a member's id, or "all"; None for mine once I have a product among these, else everyone's.
    owner: int | Literal["all"] | None = None
    category: str | None = None
    todo: Literal["video", "photo"] | None = None
    status: Status = "all"
    no_link: bool = False
    has_link: bool = False


@dataclass
class Matched:
    # What every filter but status and the two link ones matches: the tabs are counted on these.
    rows: list[AffiliateProduct]
    owner: int | Literal["all"]
    owners: list[dict]
    categories: list[str]


def stage(product: AffiliateProduct) -> Stage:
    if product.status == "approved":
        return "approved"
    return "need_info" if affiliate.short_on_counts(product) or product.price <= 0 else "pending"


def waiting_link(product: AffiliateProduct) -> bool:
    """Approved, on Shopee, with no saved link: what Custom Link still has to convert."""
    return product.status == "approved" and product.platform == "shopee" and not product.url


def approvable(product: AffiliateProduct) -> bool:
    """A draft a member may approve now."""
    return product.status != "approved" and product.lookup_requested_at is None and not affiliate.problems(product)


def match(db: DbSession, ranked: list[AffiliateProduct], filters: Filters, user_id: int) -> Matched:
    """`ranked`: the products of the filters' group, platform and search, best first."""
    counts = Counter(product.created_by_id for product in ranked)
    names = {product.created_by_id: product.created_by.name for product in ranked}
    owner = filters.owner if filters.owner is not None else (user_id if user_id in counts else "all")
    rows = ranked if owner == "all" else [product for product in ranked if product.created_by_id == owner]
    if filters.category is not None:
        rows = [product for product in rows if product.sub_id1 == filters.category]
    if filters.todo is not None:
        mine = [row for row in rows if row.created_by_id == user_id and product_content.problem(row) is None]
        made = product_content.states(db, [product.id for product in mine])
        rows = [product for product in mine if made[product.id][filters.todo] == "none"]
    return Matched(
        rows=rows,
        owner=owner,
        owners=[
            {"id": one, "name": names[one], "count": counts[one]}
            for one in sorted(counts, key=lambda one: names[one].casefold())
        ],
        categories=sorted({product.sub_id1 for product in ranked if product.sub_id1}),
    )


def narrow(rows: list[AffiliateProduct], filters: Filters) -> list[AffiliateProduct]:
    """The rows of the open tab, and of "Chưa có link" (or only those with a link, to approve them together)."""
    if filters.status != "all":
        rows = [product for product in rows if stage(product) == filters.status]
    if filters.no_link:
        rows = [product for product in rows if not product.url]
    if filters.has_link:
        rows = [product for product in rows if product.url]
    return rows


def order(rows: list[AffiliateProduct], sort: Sort) -> list[AffiliateProduct]:
    """Every order ends on the id, so a product is never on two pages nor on none."""
    if sort == "commission_desc":
        return rows  # as ranked: money per order, Mall first, sales, then the id
    keys = {
        "commission_asc": lambda p: (affiliate.expected_commission(p), p.id),
        "sold_desc": lambda p: (-p.sold, -p.id),
        "rating_desc": lambda p: (-p.rating, -p.sold, -p.id),
        "created_desc": lambda p: (-p.created_at.timestamp(), -p.id),
        "updated_desc": lambda p: (-p.commission_updated_at.timestamp(), -p.id),
    }
    return sorted(rows, key=keys[sort])


def figures(rows: list[AffiliateProduct]) -> dict:
    """The figures over the table, of everything the filters match."""
    stages = Counter(stage(product) for product in rows)
    linking = sum(waiting_link(product) for product in rows)
    return {
        "counts": {
            "all": len(rows),
            "need_info": stages["need_info"],
            "pending": stages["pending"],
            "approved": stages["approved"],
            "no_link": sum(not product.url for product in rows),
        },
        "ready_for_comments": stages["approved"] - linking,
        "waiting_link": linking,
        "approvable_with_link": sum(bool(product.url) and approvable(product) for product in rows),
    }
