"""Editing a "Săn Sale" video's episode (docs/decisions/2026-12-05-sansale-video-kind.md): a part at a time, saved as it is
typed, and the new list of what is wrong sent back with the video so the page shows it at once."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from . import sansale
from .db import get_db
from .errors import ApiError
from .models import Session
from .routes_videos import _saved
from .sessions import current_member
from .videos import ensure_unlocked, lock_video

router = APIRouter(prefix="/api/sansale")

MAX_POST_TITLE = 200


class SansalePatch(BaseModel):
    # Only the keys sent change (sansale.merged); `variants`, `callout`, `review` and `fx` keep the fields not sent.
    episode: dict | None = None
    post_title: str | None = None  # "Tiêu đề khi đăng"


@router.patch("/{video_id}")
def patch_episode(
    video_id: int,
    body: SansalePatch,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
) -> dict:
    """Changes part of the episode and/or the post's title. The episode is kept as a draft (empty texts are allowed
    while typing; `problems` says what is left to fix). A change to a price puts the time it was typed in `priced_at`, so
    "giá đã quá 24 giờ" counts from the last time a member looked at it. Returns the video, whose `sansale.problems`
    is the fresh list."""
    video = lock_video(db, video_id)
    if video.kind not in sansale.SANSALE_KINDS or not video.sansale:
        raise ApiError(409, "not_sansale", "Video này không phải kiểu “Săn Sale”")
    ensure_unlocked(db, video)
    data = dict(video.sansale)
    if body.episode:
        before = data["episode"]
        patch = {key: value for key, value in body.episode.items() if key != "priced_at"}
        episode = sansale.check_episode(sansale.merged(before, patch), video.kind, draft=True)
        if any(episode.get(key) != before.get(key) for key in ("oldPrice", "dealPrice")):
            episode["priced_at"] = datetime.now(UTC).isoformat()
        elif "priced_at" in before:
            episode["priced_at"] = before["priced_at"]
        data["episode"] = episode
    if body.post_title is not None:
        title = " ".join(body.post_title.split())
        if len(title) > MAX_POST_TITLE:
            raise sansale.invalid(f"Tiêu đề khi đăng tối đa {MAX_POST_TITLE} ký tự")
        data["post_title"] = title
    video.sansale = data  # a new object, so the JSONB column is seen as changed
    return _saved(db, video)
