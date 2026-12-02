"""A Page only carries the products of its owner's stock (docs/decisions/2026-11-30-product-owner-per-page.md): the
refusals when a post is made or a product attached, and the list of what already breaks the rule. The comment itself is
guarded where it is written (affiliate.may_carry)."""

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import object_session

from . import affiliate, stock_owner
from .errors import ApiError
from .models import (
    AffiliateProduct,
    Article,
    ArticleAffiliateProduct,
    Fanpage,
    PageQueueItem,
    Publication,
    User,
    Video,
    VideoAffiliateProduct,
)
from .videos import OPEN_POST_STATUSES, split_scenes, video_name

# The most rows "owner mismatches" lists; more than the screen is read, and each fix shortens it.
MAX_LISTED = 200


def refusal(page: Fanpage, products: list[AffiliateProduct]) -> str | None:
    """Why these products cannot go on the Page, shown to members; None when they can. TikTok Shop products never go
    in a Facebook comment, so they are not looked at."""
    wrong = [one for one in products if one.platform == "shopee" and not affiliate.of_owner(one, page)]
    if not wrong:
        return None
    if page.owner is None:
        return f"Page “{page.name}” chưa có chủ nên chưa gắn được sản phẩm: hãy bấm “Nhận Page” ở Quản lý kênh"
    names = ", ".join(f"“{one.name}” (của {one.created_by.name})" for one in wrong)
    keeper = object_session(page).get(User, stock_owner.of_page(page)) or page.owner
    return f"Page “{page.name}” chỉ nhận sản phẩm trong kho của {keeper.name}. Hãy gỡ hoặc đổi: {names}"


def destined_pages(db: DbSession, video_id: int | None = None, article_id: int | None = None) -> list[Fanpage]:
    """The Facebook Pages the video or article is on or waits to go on: its open posts, and for a video its place in a
    Page's queue."""
    target = Publication.video_id == video_id if video_id is not None else Publication.article_id == article_id
    ids = set(
        db.scalars(
            select(Publication.fanpage_id).where(
                target,
                Publication.platform == "facebook",
                Publication.fanpage_id.is_not(None),
                Publication.status.in_(OPEN_POST_STATUSES),
            )
        )
    )
    if video_id is not None:
        ids |= set(db.scalars(select(PageQueueItem.fanpage_id).where(PageQueueItem.video_id == video_id)))
    return list(db.scalars(select(Fanpage).where(Fanpage.id.in_(ids or {0})).order_by(Fanpage.id)))


def ensure_fit(
    db: DbSession, added: list[AffiliateProduct], video_id: int | None = None, article_id: int | None = None
) -> None:
    """Refuses attaching `added` to a video or article that is on, or waits for, a Page of another owner."""
    if not added:
        return
    for page in destined_pages(db, video_id, article_id):
        if reason := refusal(page, added):
            raise ApiError(409, "product_owner_mismatch", reason)


def _rows(db: DbSession, target, link, title_of_target, kind: str) -> list[dict]:
    """The open posts (and queue places) of one kind of target whose attached products are not the Page owner's."""
    wrong = (
        AffiliateProduct.platform == "shopee",
        stock_owner.sql(AffiliateProduct.created_by_id).is_distinct_from(stock_owner.sql(Fanpage.owner_id)),
    )
    linked = getattr(link, f"{kind}_id")
    posted = (
        select(target, Fanpage, AffiliateProduct, Publication)
        .join(Publication, getattr(Publication, f"{kind}_id") == target.id)
        .join(Fanpage, Fanpage.id == Publication.fanpage_id)
        .join(link, linked == target.id)
        .join(AffiliateProduct, AffiliateProduct.id == link.product_id)
        .where(Publication.platform == "facebook", Publication.status.in_(OPEN_POST_STATUSES), *wrong)
        .order_by(Publication.id.desc(), AffiliateProduct.id)
    )
    if target is Video:
        posted = posted.where(Video.manual_comment.is_(False))
    found: dict[tuple[int, int], dict] = {}

    def entry(thing, page: Fanpage, state: str) -> dict:
        if (thing.id, page.id) not in found:
            found[thing.id, page.id] = {
                "kind": kind,
                "id": thing.id,
                "title": title_of_target(thing),
                "fanpage_name": page.name,
                "owner_name": page.owner.name if page.owner else None,
                "state": state,
                "products": {},
            }
        return found[thing.id, page.id]

    for thing, page, product, post in db.execute(posted).all():
        written = "\n".join([post.comment_text or "", *(post.aff_comment_texts or [])])
        row = entry(thing, page, "published" if post.status == "published" else "waiting")
        row["products"][product.id] = {
            "name": product.name,
            "created_by": product.created_by.name,
            # Already in a comment under the post: it stays there until a member removes it.
            "in_comment": product.url in written if product.url else f"{product.name}: " in written,
        }
    if target is Video:
        queued = (
            select(Video, Fanpage, AffiliateProduct)
            .join(PageQueueItem, PageQueueItem.video_id == Video.id)
            .join(Fanpage, Fanpage.id == PageQueueItem.fanpage_id)
            .join(link, linked == Video.id)
            .join(AffiliateProduct, AffiliateProduct.id == link.product_id)
            .where(Video.manual_comment.is_(False), *wrong)
            .order_by(Video.id.desc(), AffiliateProduct.id)
        )
        for video, page, product in db.execute(queued).all():
            entry(video, page, "waiting")["products"].setdefault(
                product.id, {"name": product.name, "created_by": product.created_by.name, "in_comment": False}
            )
    return [{**row, "products": list(row["products"].values())} for row in found.values()]


def mismatches(db: DbSession) -> list[dict]:
    """Every post or queued video whose products are not its Page owner's, those still waiting first. The app changes
    none of them: a member swaps the product."""

    def video_title(video: Video) -> str:
        title, _ = split_scenes(db, video)
        return video_name(video, title)

    def article_title(article: Article) -> str:
        return (article.topic or article.caption.strip().split("\n", 1)[0])[:200] or f"Bài #{article.id}"

    rows = _rows(db, Video, VideoAffiliateProduct, video_title, "video")
    rows += _rows(db, Article, ArticleAffiliateProduct, article_title, "article")
    rows.sort(key=lambda row: row["state"] != "waiting")
    return rows[:MAX_LISTED]
