"""Editing a "Săn Sale" video's episode (docs/decisions/2026-12-05-sansale-video-kind.md): a part at a time, saved as it is
typed, and the new list of what is wrong sent back with the video so the page shows it at once."""

import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession
from starlette.background import BackgroundTask

from . import (
    clips,
    post_comments,
    remote_media,
    sansale,
    sansale_buildpc,
    sansale_intro,
    sansale_photos,
    sansale_price,
    sansale_shop,
    sansale_voice,
)
from .db import get_db
from .errors import ApiError
from .models import BuildpcSlot, Session, Video
from .routes_videos import _enqueue, _inline, _saved
from .sessions import current_member
from .storage import DirectoryStorage, get_storage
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
        patch = sansale.keyed_patch(before, patch)
        patch = _first_intro(db, video, before, patch)
        episode = sansale.settle(sansale.check_episode(sansale.merged(before, patch), video.kind, draft=True), before)
        episode = sansale_price.follow(before, episode, patch, video.kind)  # the hook and the words follow a new price
        episode = sansale_shop.follow(before, episode, video.kind)  # the closing words follow a new shop or deal price
        sansale_photos.ensure_known(data, episode)
        if any(episode.get(key) != before.get(key) for key in ("oldPrice", "dealPrice")):
            episode["priced_at"] = datetime.now(UTC).isoformat()
        elif "priced_at" in before:
            episode["priced_at"] = before["priced_at"]
        data["episode"] = episode
        if episode.get("buy_link") != before.get("buy_link"):  # the comments already written say the new link
            post_comments.ask_after_edit(db, video)
        # The app's own name follows the short name; a name a member typed is left alone.
        if data.get("name_prefix") and video.name in (None, data.get("auto_name")):
            video.name = data["auto_name"] = sansale_buildpc.internal_name(data["name_prefix"], episode)
    if body.post_title is not None:
        title = " ".join(body.post_title.split())
        if len(title) > MAX_POST_TITLE:
            raise sansale.invalid(f"Tiêu đề khi đăng tối đa {MAX_POST_TITLE} ký tự")
        data["post_title"] = title
    video.sansale = data  # a new object, so the JSONB column is seen as changed
    return _saved(db, video)


def _first_intro(db: DbSession, video: Video, before: dict, patch: dict) -> dict:
    """An episode 1 made before there were intros gets one the first time it is touched: the length its configuration
    calls for and the series' own spoken lines, the same as a new episode."""
    if "intro" in before or not isinstance(patch.get("intro"), dict) or before.get("tap") != 1:
        return patch
    if video.kind != "sansale-buildpc":
        return patch
    slot = db.scalar(select(BuildpcSlot).where(BuildpcSlot.video_id == video.id))
    variant = sansale_buildpc.intro_variant(db, slot.config) if slot is not None else "long"
    voice = patch.get("voice") if isinstance(patch.get("voice"), dict) else {}
    lines = voice.get("lines") if isinstance(voice.get("lines"), dict) else {}
    kept = (before.get("voice") or {}).get("lines") or {}
    spoken = {key: text for key, text in sansale_intro.SPOKEN.items() if key not in kept}
    return {
        **patch,
        "intro": {"variant": variant, **patch["intro"]},
        "voice": {"on": bool((before.get("voice") or {}).get("on")), **voice, "lines": {**spoken, **lines}},
    }


def _sansale(db: DbSession, video_id: int) -> Video:
    video = lock_video(db, video_id)
    if video.kind not in sansale.SANSALE_KINDS or not video.sansale:
        raise ApiError(409, "not_sansale", "Video này không phải kiểu “Săn Sale”")
    return video


@router.post("/{video_id}/voice")
def make_voice(
    video_id: int,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
) -> dict:
    """“Tạo giọng đọc”: reads the lines that have no audio for what they say now (a job, like a scene video's “Tạo giọng
    thật”). Only changed lines are made, so editing one sentence makes that sentence again; the render reuses them."""
    video = _sansale(db, video_id)
    ensure_unlocked(db, video)
    episode = video.sansale["episode"]
    if not sansale_voice.voice_on(episode):
        raise ApiError(409, "voice_off", "Video đang tắt giọng đọc")
    if not sansale_voice.lines_to_make(video, episode):
        raise ApiError(409, "voices_ready", "Mọi câu đã có giọng đọc")
    _enqueue(db, video, "voice", me)
    return _saved(db, video)


@router.get("/{video_id}/voice/{line}.mp3")
def line_audio(
    video_id: int,
    line: str,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> FileResponse:
    """The audio made for one line, to listen to it on the page."""
    video = db.get(Video, video_id)
    if video is None or video.kind not in sansale.SANSALE_KINDS or not video.sansale:
        raise ApiError(404, "video_not_found", "Không tìm thấy video")
    made = sansale_voice.made_state(video).get(line)
    return _inline(storage, made["file"] if made else None, "audio/mpeg")


@router.post("/{video_id}/photos", status_code=201)
def add_photo(
    video_id: int,
    file: UploadFile | None = File(None),
    url: str | None = Form(None),
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    """ "Dán" or "Chọn từ máy": a picture (the file, or a link the server fetches at once) kept with the video. It is put
    on a scene by saving `photo_media` with the id this answers."""
    video = _sansale(db, video_id)
    ensure_unlocked(db, video)
    if file is not None:
        added = sansale_photos.add(db, storage, video, me.user_id, file.file.read(sansale_photos.MAX_BYTES + 1))
    elif url and url.strip():
        added = sansale_photos.add_link(db, storage, video, me.user_id, url.strip())
    else:
        raise sansale.invalid("Hãy chọn ảnh hoặc dán link ảnh")
    db.commit()
    return added


@router.post("/{video_id}/clips", status_code=201)
def add_clip(
    video_id: int,
    file: UploadFile = File(...),
    start: float = Form(0.0),
    seconds: float = Form(3.0),
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    """A short clip for a feature scene: `seconds` (2–4) of the file from `start`, cut by the server and kept with the
    video like a picture (its `media_id` goes in the feature's `photo_media`)."""
    video = _sansale(db, video_id)
    ensure_unlocked(db, video)
    added = sansale_photos.add_clip(
        db, storage, video, me.user_id, file.file.read(clips.MAX_CLIP_BYTES + 1), start, seconds
    )
    db.commit()
    return added


class ClipLinkBody(BaseModel):
    url: str = ""


@router.post("/{video_id}/clip-link")
def clip_link(
    video_id: int,
    body: ClipLinkBody,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
) -> FileResponse:
    """ "Clip từ link": a TikTok video's link (or a link to a video file) fetched by the server and sent back as it is,
    so the page cuts 2–4 seconds of it as it does a file from the computer (`add_clip` then keeps the cut). Nothing is
    stored here and the video row is not locked: the download can take a minute."""
    video = db.get(Video, video_id)
    if video is None or video.kind not in sansale.SANSALE_KINDS or not video.sansale:
        raise ApiError(409, "not_sansale", "Video này không phải kiểu “Săn Sale”")
    url = body.url.strip()
    if not url:
        raise sansale.invalid("Hãy dán link video TikTok hoặc link file video")
    folder = Path(tempfile.mkdtemp(prefix="reels_cliplink_"))
    try:
        found = remote_media.download(url, folder)
        if found.clip is None:
            raise remote_media.RemoteMediaError("Link này là ảnh, không phải video: hãy dán link video TikTok")
    except remote_media.RemoteMediaError as err:
        shutil.rmtree(folder, ignore_errors=True)
        raise sansale.invalid(str(err)) from None
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    types = {".webm": "video/webm", ".mov": "video/quicktime"}
    return FileResponse(
        found.clip,
        media_type=types.get(found.clip.suffix.lower(), "video/mp4"),
        background=BackgroundTask(shutil.rmtree, folder, True),
    )


@router.get("/{video_id}/photos/{media_id}")
def get_photo(
    video_id: int,
    media_id: int,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> FileResponse:
    video = db.get(Video, video_id)
    item = sansale_photos.of(video.sansale if video else None).get(str(media_id))
    if item is None:
        raise ApiError(404, "photo_not_found", "Không tìm thấy ảnh")
    return _inline(storage, item["file"], sansale_photos.media_type(item["file"]))
