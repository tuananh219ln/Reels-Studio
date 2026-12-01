"""What the team keeps about a competitor's video before it has one of ours ("Lưu" and "Lưu nháp" in "Clone video",
docs/decisions/2026-12-01-clone-draft-and-title.md and 2026-12-02-clone-muse.md): the title and script, Whisper's
result, how the video is to be built and the prompt for Muse. One a competitor video for the whole team, the last save
winning; by Facebook's video id, so it stays when the competitor is scanned again.
"""

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session as DbSession

from .models import CompetitorCloneDraft, User

# "studio": built in the app from the script; "muse": built outside by Muse and uploaded as a finished MP4.
MUSE = "muse"


def draft_of(db: DbSession, competitor_id: int, fb_video_id: str) -> dict | None:
    found = db.execute(
        select(CompetitorCloneDraft, User.name)
        .outerjoin(User, User.id == CompetitorCloneDraft.saved_by_id)
        .where(CompetitorCloneDraft.competitor_id == competitor_id, CompetitorCloneDraft.fb_video_id == fb_video_id)
    ).first()
    if found is None:
        return None
    row, by = found
    return {
        "topic": row.title,
        "script": row.script,
        "transcript": row.transcript,
        "build": row.build,
        "knowledge_topic_id": row.knowledge_topic_id,
        "muse_prompt": row.muse_prompt,
        "by": by,
        "at": row.updated_at.isoformat(),
    }


def save(db: DbSession, competitor_id: int, fb_video_id: str, user_id: int, **fields: object) -> None:
    """Keep the given fields (title, script, transcript, build, knowledge_topic_id, muse_prompt); one left out or None
    stays as saved before, so editing the script does not lose what Whisper wrote or the prompt."""
    given = {name: value for name, value in fields.items() if value is not None}
    values = {**given, "saved_by_id": user_id, "updated_at": func.now()}
    db.execute(
        insert(CompetitorCloneDraft)
        .values(competitor_id=competitor_id, fb_video_id=fb_video_id, **{"title": "", "script": "", **values})
        .on_conflict_do_update(constraint="uq_competitor_clone_drafts_video", set_=values)
    )


def muse_groups(db: DbSession) -> list[int]:
    """The topic groups whose latest saved draft is built by Muse: the dialog starts on that for them, so each group
    remembers its way without a setting of its own."""
    latest = db.execute(
        select(CompetitorCloneDraft.knowledge_topic_id, CompetitorCloneDraft.build)
        .where(CompetitorCloneDraft.knowledge_topic_id.is_not(None))
        .distinct(CompetitorCloneDraft.knowledge_topic_id)
        .order_by(
            CompetitorCloneDraft.knowledge_topic_id,
            CompetitorCloneDraft.updated_at.desc(),
            CompetitorCloneDraft.id.desc(),
        )
    )
    return [topic_id for topic_id, build in latest if build == MUSE]


def for_muse(db: DbSession, competitor_id: int | None = None) -> list[CompetitorCloneDraft]:
    """The drafts to be built by Muse, newest first, of one competitor or of all."""
    query = select(CompetitorCloneDraft).where(CompetitorCloneDraft.build == MUSE)
    if competitor_id is not None:
        query = query.where(CompetitorCloneDraft.competitor_id == competitor_id)
    return list(db.scalars(query.order_by(CompetitorCloneDraft.updated_at.desc(), CompetitorCloneDraft.id.desc())))


def transcript_of(db: DbSession, fb_video_ids: set[str]) -> str:
    """Whisper's result kept for one of these videos, "" when there is none: what a video cloned from it carries."""
    if not fb_video_ids:
        return ""
    return (
        db.scalar(
            select(CompetitorCloneDraft.transcript)
            .where(CompetitorCloneDraft.fb_video_id.in_(fb_video_ids), CompetitorCloneDraft.transcript != "")
            .order_by(CompetitorCloneDraft.updated_at.desc())
            .limit(1)
        )
        or ""
    )
