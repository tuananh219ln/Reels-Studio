"""Departments (docs/decisions/2026-12-02-departments.md): the director's members ("muse"), each with a few Pages."""

from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from . import edit_log, page_queue, stock_owner
from .analytics import VIETNAM
from .errors import ApiError
from .models import (
    AffiliateProduct,
    Article,
    ArticleAffiliateProduct,
    Fanpage,
    KnowledgeTopic,
    PageQueueItem,
    Publication,
    User,
    Video,
    VideoAffiliateProduct,
)
from .videos import OPEN_POST_STATUSES, split_scenes, video_name

# Pages one member of a department owns at most (the owner's choice: a muse looks after two Pages).
PAGE_LIMIT = 2


def pages_owned(db: DbSession, user_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Fanpage).where(Fanpage.owner_id == user_id)) or 0


def ensure_room_for_page(db: DbSession, user: User) -> None:
    """A member of a department takes at most PAGE_LIMIT Pages; a member of none is not limited."""
    if user.department_id is not None and pages_owned(db, user.id) >= PAGE_LIMIT:
        raise ApiError(409, "page_limit", f"Mỗi thành viên trong phòng chỉ nhận tối đa {PAGE_LIMIT} Page")


def token_state(page: Fanpage) -> str:
    """What the last check of the Page's token found: "error", "ok" or "unchecked"."""
    if page.check_error:
        return "error"
    return "ok" if page.checked_at else "unchecked"


# What the confirmation lists at most; the count above it is the whole.
MAX_LISTED = 20


def accounts_tied_to_owner(page: Fanpage, to: User | None = None) -> list[str]:
    """The Page's links that belong to its stock owner's accounts (stock_owner.py), which another stock owner cannot use
    (every post path checks the account against it): they are cleared only when the stock owner changes. Handing a Page
    between the director and a member of the director's department changes none, so nothing is cleared."""
    if to is not None and stock_owner.of_page(page) == stock_owner.of_user(to):
        return []
    tied = [
        (page.shopee_account_id, "tài khoản Shopee"),
        (page.tiktok_account_id, "tài khoản TikTok"),
        (page.youtube_channel_id, "kênh YouTube"),
    ]
    return [name for value, name in tied if value is not None]


def handover_preview(db: DbSession, page: Fanpage, to: User) -> dict:
    """What the director reads before a Page changes hands (docs/decisions/2026-12-02-director-moves-pages.md): the posts
    and queue places that stay with the Page, the owner's accounts that are cleared, and the videos and articles whose
    Shopee products are not the new owner's stock."""
    posts = db.execute(
        select(Publication.video_id, Publication.article_id).where(
            Publication.fanpage_id == page.id,
            Publication.platform == "facebook",
            Publication.status.in_(OPEN_POST_STATUSES),
        )
    ).all()
    queued_ids = set(db.scalars(select(PageQueueItem.video_id).where(PageQueueItem.fanpage_id == page.id)))
    video_ids = {video for video, _ in posts if video is not None} | queued_ids
    article_ids = {article for _, article in posts if article is not None}
    foreign = (
        AffiliateProduct.platform == "shopee",
        stock_owner.sql(AffiliateProduct.created_by_id) != stock_owner.of_user(to),
    )
    affected: list[dict] = []
    if video_ids:
        found: dict[int, dict] = {}
        for video, product in db.execute(
            select(Video, AffiliateProduct)
            .join(VideoAffiliateProduct, VideoAffiliateProduct.video_id == Video.id)
            .join(AffiliateProduct, AffiliateProduct.id == VideoAffiliateProduct.product_id)
            .where(Video.id.in_(video_ids), Video.manual_comment.is_(False), *foreign)
            .order_by(Video.id.desc(), AffiliateProduct.id)
        ):
            if video.id not in found:
                title, _ = split_scenes(db, video)
                found[video.id] = {"kind": "video", "id": video.id, "title": video_name(video, title), "products": []}
            found[video.id]["products"].append(product.name)
        affected += found.values()
    if article_ids:
        found = {}
        for article, product in db.execute(
            select(Article, AffiliateProduct)
            .join(ArticleAffiliateProduct, ArticleAffiliateProduct.article_id == Article.id)
            .join(AffiliateProduct, AffiliateProduct.id == ArticleAffiliateProduct.product_id)
            .where(Article.id.in_(article_ids), *foreign)
            .order_by(Article.id.desc(), AffiliateProduct.id)
        ):
            if article.id not in found:
                title = (article.topic or article.caption.strip().split("\n", 1)[0])[:200] or f"Bài #{article.id}"
                found[article.id] = {"kind": "article", "id": article.id, "title": title, "products": []}
            found[article.id]["products"].append(product.name)
        affected += found.values()
    return {
        "page": page.name,
        "from": page.owner.name if page.owner else None,
        "to": to.name,
        "scheduled": len(posts),
        "queued": len(queued_ids),
        "cleared": accounts_tied_to_owner(page, to),
        "affected_total": len(affected),
        "affected": affected[:MAX_LISTED],
    }


def hand_page(db: DbSession, page: Fanpage, to: User, by: User) -> None:
    """Gives the Page to `to` and logs it (who, when, from whom to whom). The token, group, posting times, comment sets,
    Instagram link and brand stay; the Shopee, TikTok and YouTube links stay too while the stock owner (the director) is
    the same, and go when it changes.
    Scheduled posts and queued videos stay as they are. The caller commits."""
    # Read from `owner_id`, not `page.owner`: that relationship is not refreshed when the id changes in this session.
    previous = db.get(User, page.owner_id) if page.owner_id is not None else None
    old = previous.name if previous else None
    keeps_stock = stock_owner.of_page(page) == stock_owner.of_user(to)
    page.owner_id = to.id
    if not keeps_stock:
        page.shopee_account_id = page.tiktok_account_id = page.youtube_channel_id = None
        page.youtube_auto = False
    edit_log.record(
        db,
        edit_log.FANPAGE,
        page.id,
        "update",
        by.id,
        label=page.name,
        changes={"owner": {"old": old, "new": to.name}},
    )


MUSE_DAYS = 30


def today_bounds(at: datetime | None = None) -> tuple[datetime, datetime]:
    """Today in Vietnam time, as the two moments that bound it."""
    moment = (at or datetime.now(VIETNAM)).astimezone(VIETNAM)
    start = moment.replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + timedelta(days=1)


def percent(part: int, whole: int) -> int | None:
    return None if whole <= 0 else min(100, round(100 * part / whole))


def muse_use(db: DbSession, user_ids: list[int], at: datetime | None = None) -> dict[int, dict]:
    """Of each member's videos made in the last MUSE_DAYS days, how many Muse made (`videos.assistant_app`)."""
    since = (at or datetime.now(VIETNAM)) - timedelta(days=MUSE_DAYS)
    rows = db.execute(
        select(Video.created_by_id, func.count(), func.count().filter(Video.assistant_app == "Muse"))
        .where(Video.created_by_id.in_(user_ids), Video.created_at >= since)
        .group_by(Video.created_by_id)
    ).all()
    found = {user_id: {"videos": total, "muse": muse, "percent": percent(muse, total)} for user_id, total, muse in rows}
    return {user_id: found.get(user_id, {"videos": 0, "muse": 0, "percent": None}) for user_id in user_ids}


def page_map(db: DbSession, pages: list[Fanpage], at: datetime | None = None) -> list[dict]:
    """One row per Page for the director's map: whose it is, its token, its group, its queue and how much of today's
    posting slots are taken (posted or scheduled for today)."""
    start, end = today_bounds(at)
    ids = [page.id for page in pages]
    posted = dict(
        db.execute(
            select(Publication.fanpage_id, func.count())
            .where(
                Publication.fanpage_id.in_(ids),
                Publication.video_id.is_not(None),
                Publication.status == "published",
                Publication.published_at >= start,
                Publication.published_at < end,
            )
            .group_by(Publication.fanpage_id)
        ).all()
    )
    scheduled = dict(
        db.execute(
            select(Publication.fanpage_id, func.count())
            .where(
                Publication.fanpage_id.in_(ids),
                Publication.video_id.is_not(None),
                Publication.status == "scheduled",
                Publication.scheduled_at >= start,
                Publication.scheduled_at < end,
            )
            .group_by(Publication.fanpage_id)
        ).all()
    )
    queued = dict(
        db.execute(
            select(PageQueueItem.fanpage_id, func.count())
            .where(PageQueueItem.fanpage_id.in_(ids))
            .group_by(PageQueueItem.fanpage_id)
        ).all()
    )
    topics = {topic.id: topic.name for topic in db.scalars(select(KnowledgeTopic))}
    rows = []
    for page in pages:
        slots = len(page_queue.post_times(db, page))
        taken = posted.get(page.id, 0) + scheduled.get(page.id, 0)
        rows.append(
            {
                "id": page.id,
                "name": page.name,
                "picture_url": page.picture_url,
                "active": page.active,
                "owner": {"id": page.owner_id, "name": page.owner.name} if page.owner else None,
                "group": topics.get(page.knowledge_topic_id),
                "token": token_state(page),
                "token_error": page.check_error,
                "followers": page.followers_count,
                "queue": queued.get(page.id, 0),
                "slots": slots,
                "posted_today": posted.get(page.id, 0),
                "scheduled_today": scheduled.get(page.id, 0),
                "use_percent": percent(taken, slots),
            }
        )
    return rows
