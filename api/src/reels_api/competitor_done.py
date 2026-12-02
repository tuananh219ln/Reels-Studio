"""Which of a competitor's videos the team has made already (docs/decisions/2026-12-01-competitor-done-marks.md).

Two ways, both by Facebook's video id so that they survive a new scan: a video of ours that names the competitor's as
its source ("Clone video" saves its link; a script made elsewhere keeps a link or a downloaded file's name in
`source_note`), and a mark a member puts by hand ("Đánh dấu đã làm") for what cannot be recognised.
"""

import re
from collections.abc import Iterable

from sqlalchemy import delete, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session as DbSession

from .models import CompetitorVideoMark, KnowledgeTopic, User, Video

# A video's id in a Facebook link ("/reel/<id>", "/videos/<id>", "/videos/<slug>/<id>", "?v=<id>") or in the name of a
# file downloaded from one ("… [<id>].txt").
SOURCE_ID = re.compile(r"(?:facebook\.com/\S*?(?:reel/|videos/(?:[^/\s?]+/)?|[?&]v=)|\[)(\d{6,25})(?!\d)")
# A video cloned more often than this (copies keep their source) lists only its newest.
MAX_CLONES = 5


def source_ids(*texts: str | None) -> set[str]:
    return {found for text in texts if text for found in SOURCE_ID.findall(text)}


def done_videos(db: DbSession, competitor_id: int, fb_video_ids: Iterable[str]) -> dict[str, dict]:
    """fb video id -> {"clones": [...], "mark": {...} | None}, only for the ids made or marked already. Clones are the
    whole team's, newest first, whatever competitor they were cloned from."""
    wanted = set(fb_video_ids)
    if not wanted:
        return {}
    done: dict[str, dict] = {}

    def entry(fb_video_id: str) -> dict:
        return done.setdefault(fb_video_id, {"clones": [], "mark": None})

    sourced = db.execute(
        select(
            Video.id,
            Video.topic,
            Video.created_at,
            Video.competitor_source_url,
            Video.source_note,
            User.name,
            KnowledgeTopic.name,
        )
        .outerjoin(User, User.id == Video.created_by_id)
        .outerjoin(KnowledgeTopic, KnowledgeTopic.id == Video.knowledge_topic_id)
        .where(or_(Video.competitor_source_url.is_not(None), Video.source_note != ""))
        .order_by(Video.id.desc())
    )
    for video_id, title, created_at, url, note, by, group in sourced:
        for fb_video_id in source_ids(url, note) & wanted:
            clones = entry(fb_video_id)["clones"]
            if len(clones) < MAX_CLONES:
                clones.append(
                    {"video_id": video_id, "title": title, "by": by, "group": group, "at": created_at.isoformat()}
                )
    marks = db.execute(
        select(CompetitorVideoMark.fb_video_id, CompetitorVideoMark.created_at, User.name)
        .outerjoin(User, User.id == CompetitorVideoMark.created_by_id)
        .where(CompetitorVideoMark.competitor_id == competitor_id, CompetitorVideoMark.fb_video_id.in_(wanted))
    )
    for fb_video_id, created_at, by in marks:
        entry(fb_video_id)["mark"] = {"by": by, "at": created_at.isoformat()}
    return done


def mark(db: DbSession, competitor_id: int, fb_video_id: str, user_id: int) -> None:
    """ "Đánh dấu đã làm"; marking again keeps the first mark."""
    db.execute(
        insert(CompetitorVideoMark)
        .values(competitor_id=competitor_id, fb_video_id=fb_video_id, created_by_id=user_id)
        .on_conflict_do_nothing(constraint="uq_competitor_video_marks_video")
    )


def unmark(db: DbSession, competitor_id: int, fb_video_id: str) -> None:
    db.execute(
        delete(CompetitorVideoMark).where(
            CompetitorVideoMark.competitor_id == competitor_id, CompetitorVideoMark.fb_video_id == fb_video_id
        )
    )
