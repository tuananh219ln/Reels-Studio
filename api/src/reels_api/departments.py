"""Departments (docs/decisions/2026-12-02-departments.md): the director's members ("muse"), each with a few Pages."""

from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from . import page_queue
from .analytics import VIETNAM
from .errors import ApiError
from .models import Fanpage, KnowledgeTopic, PageQueueItem, Publication, User, Video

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
