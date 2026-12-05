"""Making the scenes of a "Săn Sale Build PC" video (docs/decisions/2026-12-03-buildpc-video.md): the narration first,
then each scene as a "Cảnh động", one after another.

There is no new job kind. A video has one active job at a time, so the chain is made of the jobs that already exist: a
member presses "Dựng cảnh" (`start`), which queues the narration ("voice") when some is missing, and every time a
"voice" or "motion" job of such a video finishes (`after_job`, called by the worker and by a render machine's `done`)
the next scene's motion job is queued. The narration comes first because a scene's motion keeps its entrance at one
speed and only its hold follows the narration's length (buildpc_scenes), so it needs the seconds the voice made.

The chain's state is `video.buildpc["build"]`: `todo`, the scene ids still to make, and `error`, the message of the
scene that could not be made (the chain stops there; "Dựng cảnh" starts it again from the first scene). It is absent
when no chain runs. A failed job does not call `after_job`, so a failure stops the chain by itself.
"""

import logging
from types import SimpleNamespace

from PIL import Image
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DbSession

from reels_render.ffmpeg import find_tools

from . import audio_cues, buildpc_scenes, motion
from .errors import ApiError
from .models import Scene, SceneSound, Video
from .storage import DirectoryStorage

log = logging.getLogger(__name__)

SFX_ORIGIN = "auto_buildpc"  # SceneSound.origin of the template's sounds; sync_sfx owns those rows


def scene_ids(video: Video) -> list[tuple[int, str]]:
    """The video's scenes as (scene id, template scene id), in order."""
    return [(row["scene_id"], row["id"]) for row in (video.buildpc or {}).get("scenes") or []]


def _episode(video: Video) -> dict:
    """The checked episode without the bookkeeping kept beside it."""
    return {k: v for k, v in (video.buildpc or {}).items() if k not in ("scenes", "build")}


def scene_cues(video: Video, scene: Scene, template_id: str, storage: DirectoryStorage) -> list[float] | None:
    """The second each phrase of the scene's narration starts, measured on its MP3 (audio_cues), for the scenes whose
    hits follow the narration; None for the others, for a scene with no narration made from its current text, and when
    FFmpeg is missing: the scene then keeps its equal shares."""
    from .videos import made_voice_seconds, spoken

    if template_id not in buildpc_scenes.CUED or made_voice_seconds(video, scene) is None:
        return None
    if not scene.voice_key or not storage.exists(scene.voice_key):
        return None
    try:
        ffmpeg = find_tools().ffmpeg
    except Exception:  # no FFmpeg on this machine: the scene is made without cues, as before
        return None
    return audio_cues.cues_of(ffmpeg, storage.path(scene.voice_key), spoken(video, scene), scene.voice_seconds) or None


def _set_build(video: Video, build: dict | None) -> None:
    data = {k: v for k, v in (video.buildpc or {}).items() if k != "build"}
    if build is not None:
        data["build"] = build
    video.buildpc = data  # a new dict: the column is only saved when it is reassigned


def start(db: DbSession, video: Video, me) -> None:
    """ "Dựng cảnh": make every scene again, narration first. The caller holds the video lock and commits."""
    from . import routes_videos
    from .jobs import spoken
    from .videos import ensure_unlocked, made_voice_seconds, split_scenes

    if video.mode != "buildpc" or not video.buildpc:
        raise ApiError(409, "not_episode", "Chỉ video “Săn Sale Build PC” mới dựng cảnh theo tập")
    ensure_unlocked(db, video)
    ids = [scene_id for scene_id, _ in scene_ids(video)]
    if not ids:
        raise ApiError(409, "no_scenes", "Video chưa có cảnh nào")
    _set_build(video, {"todo": ids})
    title, scenes = split_scenes(db, video)
    missing = video.voice_enabled and any(
        scene is not None and spoken(video, scene) and made_voice_seconds(video, scene) is None
        for scene in (title, *scenes)
    )
    if missing:
        routes_videos._enqueue(db, video, "voice", me)
    else:
        db.flush()  # the scene's motion job is queued here, not after a job that never runs
        queue_next(db, video, me)


def photo_info(scene: Scene, storage: DirectoryStorage) -> tuple[str, bool]:
    """How the render will show the scene's photo: the file name it gives it (assets/photo.<the file's own extension>, as
    motion.request copies the scene's photo or keeps the one of the last build) and whether it is a cut-out (a picture with
    transparency), so the scene can name the file and light a cut-out's edge. No photo yet: the default name."""
    key = (
        scene.image_key
        if scene.image_key and storage.exists(scene.image_key)
        else (scene.motion or {}).get("photo_key")
    )
    if not key or not storage.exists(key):
        return "photo.jpg", False
    name = "photo." + key.rsplit(".", 1)[-1].lower()
    try:
        with Image.open(storage.path(key)) as picture:
            alpha = picture.convert("RGBA").getchannel("A").getextrema()[0] < 255
    except OSError:
        alpha = False
    return name, alpha


def queue_next(db: DbSession, video: Video, me, storage: DirectoryStorage | None = None) -> None:
    """Queue the motion job of the next scene in the chain; at the end of the chain, drop its state. Stops with the
    reason kept in `build.error` when the scene cannot be made."""
    from .storage import get_storage

    storage = storage or get_storage()
    build = (video.buildpc or {}).get("build")
    if build is None or build.get("error"):
        return
    episode, ids = _episode(video), dict(scene_ids(video))
    todo = list(build.get("todo") or [])
    while todo:
        scene_id = todo.pop(0)
        scene = db.get(Scene, scene_id)
        if scene is None or scene_id not in ids:
            continue  # a member deleted it meanwhile
        _set_build(video, {"todo": todo})
        db.commit()  # motion.request locks the video again and re-reads it: what is kept must be saved first
        try:
            cues = scene_cues(video, scene, ids[scene_id], storage)
            photo, cutout = photo_info(scene, storage)
            markup = buildpc_scenes.build(ids[scene_id], episode, scene.seconds, cues=cues, photo=photo, cutout=cutout)
            motion.request(db, storage, scene_id, markup, scene.seconds, me)
        except ApiError as err:
            db.rollback()
            video = db.get(Video, video.id, populate_existing=True)
            _set_build(video, {"todo": todo, "error": f"{ids[scene_id]}: {err.message}"})
            db.commit()
            log.warning("Video %s: scene %s could not be queued: %s", video.id, ids[scene_id], err.message)
        return
    _set_build(video, None)
    db.commit()


def sync_sfx(db: DbSession, video: Video, scene_id: int, storage: DirectoryStorage | None = None) -> None:
    """Puts the template's sounds on the scene, in place of the ones it had put there before; a member's own stay."""
    from .storage import get_storage

    scene = db.get(Scene, scene_id)
    ids = dict(scene_ids(video))
    if scene is None or scene_id not in ids:
        return
    cues = scene_cues(video, scene, ids[scene_id], storage or get_storage())
    for old in [sound for sound in scene.sounds if sound.origin == SFX_ORIGIN]:
        scene.sounds.remove(old)
    for slot, (name, start) in enumerate(buildpc_scenes.sfx(ids[scene_id], _episode(video), scene.seconds, cues)):
        scene.sounds.append(SceneSound(sound=name, start=start, volume="normal", origin=SFX_ORIGIN, slot_index=slot))
    db.commit()


def after_job(db: DbSession, job, storage: DirectoryStorage) -> None:
    """Called when a "voice" or "motion" job has finished well: the chain goes on. Never raises: a problem with the
    chain must not fail the job that has already succeeded (a job a member queued meanwhile wins, as for the photo
    search)."""
    if job.kind not in ("voice", "motion") or job.video_id is None:
        return
    try:
        video = db.get(Video, job.video_id, populate_existing=True)
        if video is None or video.mode != "buildpc" or "build" not in (video.buildpc or {}):
            return
        if job.kind == "motion" and job.scene_id is not None:
            sync_sfx(db, video, job.scene_id, storage)
        queue_next(db, video, SimpleNamespace(user_id=job.created_by_id), storage)
    except IntegrityError:
        db.rollback()
        log.info('Video %s: another job is queued, the scene chain waits for "Dựng cảnh"', job.video_id)
    except Exception:
        db.rollback()
        log.exception("Video %s: the scene chain failed", job.video_id)
