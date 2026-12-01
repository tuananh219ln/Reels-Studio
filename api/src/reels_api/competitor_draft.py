"""The saved title and script of a competitor's video before it is cloned ("Lưu nháp",
docs/decisions/2026-12-01-clone-draft-and-title.md): one a video for the whole team, the last save winning. By
Facebook's video id, so it stays when the competitor is scanned again.
"""

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session as DbSession

from .models import CompetitorCloneDraft, User


def draft_of(db: DbSession, competitor_id: int, fb_video_id: str) -> dict | None:
    row = db.execute(
        select(
            CompetitorCloneDraft.title,
            CompetitorCloneDraft.script,
            CompetitorCloneDraft.transcript,
            CompetitorCloneDraft.updated_at,
            User.name,
        )
        .outerjoin(User, User.id == CompetitorCloneDraft.saved_by_id)
        .where(CompetitorCloneDraft.competitor_id == competitor_id, CompetitorCloneDraft.fb_video_id == fb_video_id)
    ).first()
    if row is None:
        return None
    title, script, transcript, updated_at, by = row
    return {"topic": title, "script": script, "transcript": transcript, "by": by, "at": updated_at.isoformat()}


def save(
    db: DbSession,
    competitor_id: int,
    fb_video_id: str,
    user_id: int,
    title: str,
    script: str,
    transcript: str | None = None,
) -> None:
    """`transcript` None keeps the one saved before: editing the script does not lose what Whisper wrote."""
    values = {"title": title, "script": script, "saved_by_id": user_id, "updated_at": func.now()}
    if transcript is not None:
        values["transcript"] = transcript
    db.execute(
        insert(CompetitorCloneDraft)
        .values(competitor_id=competitor_id, fb_video_id=fb_video_id, **values)
        .on_conflict_do_update(constraint="uq_competitor_clone_drafts_video", set_=values)
    )
