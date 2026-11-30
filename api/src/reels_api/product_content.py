"""What has been made from each affiliate product, which products are next ("Nên làm"), and the words a photo post of
a product starts with (docs/decisions/2026-11-30-content-from-products.md)."""

import re

from sqlalchemy import and_, select
from sqlalchemy.orm import Session as DbSession

from . import affiliate
from .models import AffiliateProduct, ArticleAffiliateProduct, PageQueueItem, Publication, VideoAffiliateProduct
from .script_text import ScriptScene, scene_of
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
# A product video's scenes: a listing's name is cut to its first words, and a line is no longer than a scene may show.
SHORT_NAME_WORDS = 8
MAX_LINE_LENGTH = 500
# Spoken over the price, which is only shown: no figure is read out.
PRICE_VOICE = "Xem giá và đặt mua ở link trong bình luận nhé"
BRACKETS = re.compile(r"\[[^\]]*\]|【[^】]*】|\([^)]*\)")


def states(db: DbSession, product_ids: list[int]) -> dict[int, dict[str, str]]:
    """For each product, the furthest state of the videos and of the photo posts it is attached to."""
    found = {product_id: dict.fromkeys(KINDS, "none") for product_id in product_ids}
    if not product_ids:
        return found

    def reach(product_id: int, kind: str, state: str) -> None:
        if STATES.index(state) > STATES.index(found[product_id][kind]):
            found[product_id][kind] = state

    at = now()
    for kind, link, target, posted in (
        ("video", VideoAffiliateProduct, VideoAffiliateProduct.video_id, Publication.video_id),
        ("photo", ArticleAffiliateProduct, ArticleAffiliateProduct.article_id, Publication.article_id),
    ):
        rows = db.execute(
            select(link.product_id, Publication.status, Publication.scheduled_at)
            .select_from(link)
            .outerjoin(Publication, and_(posted == target, Publication.status.in_((*WAITING_STATUSES, "published"))))
            .where(link.product_id.in_(product_ids))
        )
        for product_id, status, scheduled_at in rows:
            if status is None:
                reach(product_id, kind, "draft")
            elif status == "published" or (status == "scheduled" and scheduled_at is not None and scheduled_at <= at):
                reach(product_id, kind, "published")
            else:
                reach(product_id, kind, "scheduled")
    queued = select(VideoAffiliateProduct.product_id).join(
        PageQueueItem, PageQueueItem.video_id == VideoAffiliateProduct.video_id
    )
    for product_id in db.scalars(queued.where(VideoAffiliateProduct.product_id.in_(product_ids))):
        reach(product_id, "video", "scheduled")
    return found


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


def short_name(product: AffiliateProduct) -> str:
    """The listing's name without its bracketed tags, up to the first separator and a few words."""
    whole = " ".join(product.name.replace("*", "").split())
    name = " ".join(BRACKETS.sub(" ", whole).split()) or whole
    head = re.split(r"\s*[,|]\s*|\s+[-–—]\s+", name)[0] or name
    return " ".join(head.split()[:SHORT_NAME_WORDS])


def video_scenes(product: AffiliateProduct) -> tuple[ScriptScene, list[ScriptScene]]:
    """The title and the scenes a product's draft video starts with: the sheet's hook (else the name), the name under a
    hook, up to three benefits, then the price. Only the product's own words and figures: nothing is made up."""
    name = short_name(product)

    def scene(words: str) -> ScriptScene:
        words = " ".join(words.replace("*", "").split())[:MAX_LINE_LENGTH]
        return scene_of(words, words, [name])

    hook = (product.hook or "").strip()
    benefits = [one for one in product.benefits or [] if one][:MAX_BENEFITS]
    shown = ([name] if hook else []) + benefits
    price = scene_of(f"Giá chỉ từ *{_grouped(product.price)}đ*\nLink ở bình luận", PRICE_VOICE, [name])
    return scene(hook or name), [*(scene(words) for words in shown), price]
