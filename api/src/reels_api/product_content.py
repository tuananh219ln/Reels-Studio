"""What has been made from each affiliate product, which products are next ("Nên làm"), and the words a photo post of
a product starts with (docs/decisions/2026-11-30-content-from-products.md)."""

from sqlalchemy import and_, select
from sqlalchemy.orm import Session as DbSession

from . import affiliate
from .models import (
    AffiliateProduct,
    Article,
    ArticleAffiliateProduct,
    PageQueueItem,
    Publication,
    Video,
    VideoAffiliateProduct,
)
from .sessions import now

# What was made from a product, furthest last: nothing, a video or post not sent anywhere, one waiting to go out, one
# that is out.
STATES = ("none", "draft", "scheduled", "published")
# A product's two kinds of content: a video, and a photo post ("Bài viết").
KINDS = ("video", "photo")
WAITING_STATUSES = ("pending", "pending_link", "scheduled", "private")
# The line the comment under a product's photo post opens with; the app adds "name: link" after it.
PINNED_COMMENT = "🛒 Link sản phẩm:"
MAX_BENEFITS = 3
MAX_ITEM_NAME = 120


def made(db: DbSession, product_ids: list[int]) -> dict[int, dict[str, list[dict]]]:
    """For each product, the videos and the photo posts it is attached to, newest first, each `{id, name, state,
    created_at}`."""
    found: dict[int, dict[str, dict[int, dict]]] = {
        product_id: {kind: {} for kind in KINDS} for product_id in product_ids
    }
    if not product_ids:
        return {}

    def reach(product_id: int, kind: str, item_id: int, state: str) -> None:
        item = found[product_id][kind][item_id]
        if STATES.index(state) > STATES.index(item["state"]):
            item["state"] = state

    at = now()
    for kind, link, target, posted, made_from, names in (
        (
            "video",
            VideoAffiliateProduct,
            VideoAffiliateProduct.video_id,
            Publication.video_id,
            Video,
            (Video.name, Video.topic),
        ),
        (
            "photo",
            ArticleAffiliateProduct,
            ArticleAffiliateProduct.article_id,
            Publication.article_id,
            Article,
            (Article.topic, Article.caption),
        ),
    ):
        rows = db.execute(
            select(link.product_id, target, *names, made_from.created_at, Publication.status, Publication.scheduled_at)
            .select_from(link)
            .join(made_from, made_from.id == target)
            .outerjoin(Publication, and_(posted == target, Publication.status.in_((*WAITING_STATUSES, "published"))))
            .where(link.product_id.in_(product_ids))
        )
        for product_id, item_id, first, second, created_at, status, scheduled_at in rows:
            found[product_id][kind].setdefault(
                item_id,
                {
                    "id": item_id,
                    "name": _item_name(first, second, item_id),
                    "state": "draft",
                    "created_at": created_at.isoformat(),
                },
            )
            if status is None:
                continue
            if status == "published" or (status == "scheduled" and scheduled_at is not None and scheduled_at <= at):
                reach(product_id, kind, item_id, "published")
            else:
                reach(product_id, kind, item_id, "scheduled")
    queued = select(VideoAffiliateProduct.product_id, VideoAffiliateProduct.video_id).join(
        PageQueueItem, PageQueueItem.video_id == VideoAffiliateProduct.video_id
    )
    for product_id, video_id in db.execute(queued.where(VideoAffiliateProduct.product_id.in_(product_ids))):
        reach(product_id, "video", video_id, "scheduled")
    return {
        product_id: {
            kind: sorted(items.values(), key=lambda item: item["id"], reverse=True) for kind, items in kinds.items()
        }
        for product_id, kinds in found.items()
    }


def _item_name(first: str | None, second: str | None, item_id: int) -> str:
    """A video's name else its topic; a post's topic else its caption's first line; else its number."""
    words = (first or second or "").replace("*", "").strip()
    return words.split("\n")[0][:MAX_ITEM_NAME] or f"#{item_id}"


def state_of(items: list[dict]) -> str:
    """The furthest state among a product's videos, or among its photo posts."""
    return max((item["state"] for item in items), key=STATES.index, default="none")


def states(db: DbSession, product_ids: list[int]) -> dict[int, dict[str, str]]:
    """For each product, the furthest state of the videos and of the photo posts it is attached to."""
    return {
        product_id: {kind: state_of(items) for kind, items in kinds.items()}
        for product_id, kinds in made(db, product_ids).items()
    }


def link_waiting(product: AffiliateProduct) -> bool:
    """The member's sheet gives another link, waiting for them to take or keep."""
    return bool(product.pending_link) and not product.pending_link.get("dismissed")


def problem(product: AffiliateProduct) -> str | None:
    """Why no new content should be made from the product now, shown to members; None when it is ready."""
    if product.platform != "shopee":
        return "Chỉ làm nội dung tự động từ sản phẩm Shopee"
    if not affiliate.usable(product):
        return "Sản phẩm phải được duyệt và còn đạt tiêu chí"
    if not product.url:
        return "Sản phẩm chưa có link affiliate"
    if affiliate.paused(product):
        return "Ghi chú trong sheet đang để TREO hoặc BỎ"
    if link_waiting(product):
        return "Sản phẩm có link mới chờ xác nhận trong “Đồng bộ sheet”"
    return None


def _grouped(number: int) -> str:
    return f"{number:,}".replace(",", ".")


def caption(product: AffiliateProduct) -> str:
    """The photo post's caption from the sheet's hook and benefits and the product's own figures; "" when the sheet
    gives no hook or no benefit, for a member or their assistant to write. Nothing is made up."""
    benefits = [one for one in product.benefits or [] if one][:MAX_BENEFITS]
    if not product.hook or not benefits:
        return ""
    facts = []
    if product.sold:
        facts.append(f"{_grouped(product.sold)} lượt bán")
    if product.rating:
        facts.append(f"{product.rating:g}".replace(".", ",") + "★")
    price = f"💰 Giá chỉ từ {_grouped(product.price)}đ" + (f" — {', '.join(facts)}" if facts else "")
    return "\n".join([product.hook, "", *(f"✅ {one}" for one in benefits), "", price])
