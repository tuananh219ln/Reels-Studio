"""A video made from a finished MP4 ("MP4 tải lên", mode "upload"): the file is the video's MP4 as it is until a
member adds words or music over it. A member sends it on the web, Muse through MCP; both come here, so the checks, the
plan link and the gate are one (docs/decisions/2026-11-26-upload-mp4.md, 2026-11-30-upload-text-music.md).

The video has no scenes. Its MP4 is `mp4_key`, so every posting route reads it like any other; the sent file is kept in
`source_mp4`. "Xuất video" (a render job) makes the MP4 from the sent file with the texts and music, or goes back to the
sent file when both are gone. The fingerprint (`rendered_signature`) covers the sent file's hash and what was added, so
the review gate holds for exactly the MP4 it saw.
"""

import base64
import hashlib
import io
import json
import secrets
import subprocess
import tempfile
import unicodedata
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from reels_render.errors import InputError
from reels_render.ffmpeg import find_tools
from reels_render.finish import draw_text

from . import knowledge, media_cleanup, review
from .errors import ApiError
from .models import KnowledgeTopic, Publication, Session, TopicPlanItem, Video
from .script_rules import banned_hits
from .storage import DirectoryStorage
from .video_options import render_options
from .videos import active_job, ensure_unlocked, lock_video, new_key, render_signature, upload_signature

UPLOAD = "upload"
MAX_BYTES = 200 * 1024 * 1024
MIN_SECONDS, MAX_SECONDS = 3, 90
GOOD_SECONDS = (15, 60)
MIN_SHORT_SIDE = 540
CODECS = {"h264", "hevc"}
IDEMPOTENCY_WINDOW = timedelta(hours=24)
MAX_TITLE = 200


def is_upload(video: Video) -> bool:
    return video.mode == UPLOAD


def invalid_media(reason: str) -> ApiError:
    return ApiError(400, "invalid_media", reason)


def _run(argv: list[str]) -> bytes:
    try:
        return subprocess.run(argv, check=True, capture_output=True, timeout=60).stdout
    except (subprocess.SubprocessError, OSError):
        raise invalid_media("Không đọc được file này, hãy kiểm tra đó là file MP4 không bị hỏng") from None


def inspect(path: Path) -> tuple[dict, list[dict]]:
    """What ffprobe reads from the file and the soft findings as QC checks (`{label, status: "warn", detail}`);
    a hard failure raises `invalid_media` with its reason."""
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise ApiError(413, "file_too_large", f"File quá {MAX_BYTES // 1024 // 1024} MB, hãy nén nhỏ hơn")
    with open(path, "rb") as file:
        head = file.read(12)
    if head[4:8] != b"ftyp":
        raise invalid_media("Đây không phải file MP4 (hoặc MOV): hãy xuất video ra định dạng MP4")
    raw = _run([find_tools().ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)])
    try:
        data = json.loads(raw)
    except ValueError:
        raise invalid_media("Không đọc được file này, hãy kiểm tra đó là file MP4 không bị hỏng") from None
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video is None or not video.get("width") or not video.get("height"):
        raise invalid_media("File không có hình, hãy kiểm tra file MP4")
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    width, height = int(video["width"]), int(video["height"])
    # A phone's rotation tag swaps the shown sides.
    rotation = abs(int(float(video.get("tags", {}).get("rotate", 0) or 0)))
    for side in video.get("side_data_list", []) or []:
        rotation = abs(int(float(side.get("rotation", rotation) or 0)))
    if rotation in (90, 270):
        width, height = height, width
    try:
        duration = float(video.get("duration") or data["format"]["duration"])
    except (KeyError, TypeError, ValueError):
        raise invalid_media("Không đọc được thời lượng của file") from None
    codec = str(video.get("codec_name", ""))
    if codec not in CODECS:
        raise invalid_media(f"Video dùng codec {codec or 'không rõ'}: cần H.264 hoặc HEVC, hãy xuất lại file MP4")
    if min(width, height) < MIN_SHORT_SIDE:
        raise invalid_media(f"Video {width}×{height} quá nhỏ: cạnh ngắn cần từ {MIN_SHORT_SIDE} px")
    if duration < MIN_SECONDS or duration > MAX_SECONDS:
        raise invalid_media(f"Video dài {duration:.1f}s: cần từ {MIN_SECONDS} đến {MAX_SECONDS} giây")
    try:
        numerator, _, denominator = str(video.get("avg_frame_rate", "0/1")).partition("/")
        fps = round(float(numerator) / float(denominator or 1), 2) if float(denominator or 1) else 0.0
    except ValueError:
        fps = 0.0
    info = {
        "width": width,
        "height": height,
        "duration_s": round(duration, 2),
        "fps": fps,
        "video_codec": codec,
        "audio_codec": audio.get("codec_name") if audio else None,
        "has_audio": audio is not None,
    }
    warns: list[str] = []
    if codec == "hevc":
        warns.append("Video mã hoá HEVC: một số nền tảng không nhận, nên xuất H.264")
    if abs(width / height - 9 / 16) > 0.01:
        warns.append(f"Video {width}×{height} không phải khung 9:16")
    elif (width, height) != (1080, 1920):
        warns.append(f"Video {width}×{height}, nên là 1080×1920")
    if not GOOD_SECONDS[0] <= duration <= GOOD_SECONDS[1]:
        warns.append(f"Video dài {duration:.1f}s, nên từ {GOOD_SECONDS[0]} đến {GOOD_SECONDS[1]} giây")
    if audio is None:
        warns.append("Video không có âm thanh")
    return info, [{"label": "MP4 tải lên", "status": "warn", "detail": text} for text in warns]


def _thumbnail(path: Path, at: float, duration: float) -> bytes | None:
    at = min(max(at, 0), max(duration - 0.1, 0))
    try:
        return (
            _run(
                [
                    find_tools().ffmpeg,
                    "-v",
                    "error",
                    "-nostdin",
                    "-ss",
                    f"{at:.2f}",
                    "-i",
                    str(path),
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale=540:-2",
                    "-f",
                    "image2pipe",
                    "-vcodec",
                    "mjpeg",
                    "-",
                ]
            )
            or None
        )
    except ApiError:
        return None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        while chunk := file.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def clean_text(value: str | None, limit: int) -> str:
    return unicodedata.normalize("NFC", (value or "").strip())[:limit]


def text_preview(video: Video, text: str) -> dict:
    """One text's box as "Xuất video" will draw it, for the page to lay over the sent file: the picture, its size on
    the 1080×1920 template and the edges it keeps to."""
    if not is_upload(video):
        raise ApiError(409, "not_upload", "Chỉ video “MP4 tải lên” mới thêm chữ kiểu này")
    options = render_options(video)
    try:
        box = draw_text(clean_text(text, len(text)), options)
    except InputError as err:
        raise ApiError(422, "invalid_value", str(err)) from None
    data = io.BytesIO()
    box.save(data, "PNG")
    profile = options.profile
    return {
        "image": f"data:image/png;base64,{base64.b64encode(data.getvalue()).decode()}",
        "width": box.width,
        "height": box.height,
        "area": {
            "left": profile.text_left,
            "top": profile.text_top_min,
            "right": profile.text_right,
            "bottom": profile.subtitle_bottom,
            "inset": 0,
            "home": None,
        },
    }


def _qc(checks: list[dict]) -> dict:
    return {"status": "warn" if checks else "pass", "checks": checks}


def _set_thumbnail(storage: DirectoryStorage, video: Video, path: Path, at: float, duration: float) -> None:
    frame = _thumbnail(path, at, duration)
    if frame is None:
        video.thumbnail_key = None
        return
    video.thumbnail_key = new_key(video.id, "thumb", "jpg")
    storage.save_bytes(video.thumbnail_key, frame)


def _store(
    db: DbSession,
    storage: DirectoryStorage,
    video: Video,
    path: Path,
    me: Session,
    note: str | None,
    thumbnail_at: float,
) -> list[str]:
    """Put the sent file on the video: its MP4, its facts and its thumbnail. Texts and music already chosen stay, to be
    put over the new file by "Xuất video". Returns the keys the video had, for the caller to delete after the commit."""
    info, checks = inspect(path)
    sha = _sha256(path)
    previous = video.source_mp4 or {}
    old = list({key for key in (video.mp4_key, video.thumbnail_key, previous.get("storage_key")) if key})
    key = new_key(video.id, "upload", "mp4")
    storage.save_file(key, path)
    video.mp4_key, video.mp4_seconds = key, info["duration_s"]
    video.source_mp4 = {
        "storage_key": key,
        "url": f"/api/videos/{video.id}/video.mp4",
        "size_bytes": path.stat().st_size,
        "sha256": sha,
        "uploaded_at": datetime.now(UTC).isoformat(),
        "uploaded_by": me.user_id,
        **({"texts": previous["texts"]} if "texts" in previous else {}),
    }
    video.media_info = info
    video.qc = _qc(checks)
    video.rendered_signature = upload_signature(video, {})  # the file alone: anything added is still to be exported
    video.rendered_at = datetime.now(UTC)
    video.render_seconds = None
    if note is not None:
        video.upload_note = clean_text(note, 1000) or None
    _set_thumbnail(storage, video, path, thumbnail_at, info["duration_s"])
    return old


def _idea(db: DbSession, item_id: int, group: KnowledgeTopic, replace_existing: bool) -> TopicPlanItem:
    idea = db.scalar(select(TopicPlanItem).where(TopicPlanItem.id == item_id).with_for_update())
    if idea is None:
        raise ApiError(404, "plan_item_not_found", "Không tìm thấy ý tưởng trong kế hoạch (có thể đã bị xoá)")
    if idea.knowledge_topic_id != group.id:
        raise ApiError(422, "invalid_value", "Ý tưởng này thuộc nhóm chủ đề khác")
    if idea.video_id is not None and not replace_existing:
        raise ApiError(409, "plan_item_taken", f"Ý tưởng này đã có video #{idea.video_id}")
    return idea


def existing(db: DbSession, key: str | None) -> Video | None:
    """The video an earlier send with the same key made in the last 24 hours."""
    if not key:
        return None
    return db.scalar(
        select(Video)
        .where(Video.upload_key == key, Video.created_at > datetime.now(UTC) - IDEMPOTENCY_WINDOW)
        .order_by(Video.id.desc())
        .limit(1)
    )


def create(
    db: DbSession,
    storage: DirectoryStorage,
    me: Session,
    path: Path,
    *,
    topic_id: int,
    plan_item_id: int | None = None,
    title: str | None = None,
    caption: str = "",
    hashtags: list[str] | None = None,
    pinned_comment_text: str = "",
    title_options: list[str] | None = None,
    thumbnail_at_s: float = 1,
    upload_note: str | None = None,
    idempotency_key: str | None = None,
    replace_existing: bool = False,
    via: str = "",
    app: str = "",
) -> Video:
    """A new "MP4 tải lên" video, in the draft state with its MP4 already there, linked to a plan idea when given. The
    caller commits; a refused file leaves nothing behind."""
    group = db.get(KnowledgeTopic, topic_id)
    if group is None:
        raise ApiError(422, "invalid_value", "Hãy chọn nhóm chủ đề")
    idea = _idea(db, plan_item_id, group, replace_existing) if plan_item_id is not None else None
    name = clean_text(title, MAX_TITLE) or (idea.topic if idea else "") or Path(path.name).stem[:MAX_TITLE] or "MP4"
    video = Video(
        topic=name,
        name=name,
        knowledge_topic_id=group.id,
        mode=UPLOAD,
        has_script=False,
        created_by_id=me.user_id,
        caption=clean_text(caption, 5000),
        hashtags=[tag.strip() for tag in (hashtags or []) if tag.strip()][:30],
        pinned_survey=clean_text(pinned_comment_text, 2000),
        title_options=[clean_text(one, MAX_TITLE) for one in (title_options or []) if one.strip()][:10],
        written_via=via,
        assistant_app=app,
        upload_key=idempotency_key or None,
        upload_note=clean_text(upload_note, 1000) or None,
    )
    db.add(video)
    db.flush()
    try:
        _store(db, storage, video, path, me, None, thumbnail_at_s)
        if idea is not None:
            if idea.video_id is not None:
                _free_old(db, idea.video_id)
            idea.video_id = video.id
        review.record(db, video, "uploaded", actor_id=me.user_id, channel=via or "web")
        db.flush()
    except BaseException:
        db.rollback()
        storage.delete_prefix(f"videos/{video.id}")
        raise
    return video


def _free_old(db: DbSession, video_id: int) -> None:
    """`replace_existing`: the idea lets go of its old video; the old video stays, unlinked."""
    idea = db.scalar(select(TopicPlanItem).where(TopicPlanItem.video_id == video_id))
    if idea is not None:
        idea.video_id = None
        db.flush()


def replace(
    db: DbSession,
    storage: DirectoryStorage,
    me: Session,
    video_id: int,
    path: Path,
    note: str | None = None,
) -> Video:
    """A new MP4 for an upload video that is not posted yet. Caption, plan idea and the rest stay; the video goes back
    to review and what was planned for the old file is withdrawn, as after a render (the gate holds for one file)."""
    video = lock_video(db, video_id)
    if not is_upload(video):
        raise ApiError(409, "not_upload", "Chỉ thay được MP4 của video “MP4 tải lên”")
    if _posted(db, video):
        raise ApiError(409, "already_posted", "Video đã đăng, không thay MP4 được")
    if active_job(db, video.id) is not None:
        raise ApiError(409, "video_locked", "Video đang có việc chạy (đăng bài), hãy đợi xong")
    old = _store(db, storage, video, path, me, note, 1)
    review.record(db, video, "mp4_replaced", actor_id=me.user_id, channel="web")
    db.commit()
    for key in old:
        storage.delete(key)
    review.after_render(db, video.id)
    return video


def set_texts(db: DbSession, video_id: int, texts: list[dict]) -> Video:
    """The words to lay over an upload video, each `{text, position, start, end, x, y}` (`x`, `y`: where its box was
    dragged); an empty list removes them. Nothing is drawn until "Xuất video". A text that cannot be drawn is refused
    here, with its number."""
    video = lock_video(db, video_id)
    if not is_upload(video):
        raise ApiError(409, "not_upload", "Chỉ video “MP4 tải lên” mới thêm chữ kiểu này")
    ensure_unlocked(db, video)
    seconds = (video.media_info or {}).get("duration_s", MAX_SECONDS)
    options = render_options(video)
    saved: list[dict] = []
    for number, item in enumerate(texts, 1):
        words = clean_text(item["text"], len(item["text"]))
        if not words:
            raise ApiError(422, "invalid_value", f"Chữ {number}: hãy nhập chữ hoặc bỏ dòng này")
        start = round(float(item["start"]), 1)
        end = None if item["end"] is None else round(float(item["end"]), 1)
        if start >= seconds:
            raise ApiError(422, "invalid_value", f"Chữ {number}: giây bắt đầu phải nhỏ hơn độ dài video ({seconds}s)")
        if end is not None and end <= start:
            raise ApiError(422, "invalid_value", f"Chữ {number}: giây kết thúc phải sau giây bắt đầu")
        try:
            draw_text(words, options)
        except InputError as err:
            raise ApiError(422, "invalid_value", f"Chữ {number}: {err}") from None
        dragged = {}
        if item.get("x") is not None and item.get("y") is not None:
            dragged = {"x": item["x"], "y": item["y"]}
        saved.append({"text": words, "position": item["position"], "start": start, "end": end, **dragged})
    video.source_mp4 = {**(video.source_mp4 or {}), "texts": saved}
    db.commit()
    return video


def ensure_exportable(db: DbSession, video: Video) -> None:
    """ "Xuất video" needs something to change: texts or music added, changed or removed since the MP4 was made."""
    if video.rendered_signature == render_signature(video, None, []):
        raise ApiError(409, "upload_video", "Chưa có thay đổi để xuất: hãy thêm chữ hoặc nhạc cho video")
    media_cleanup.ensure_media(video, "render")


def save_export(
    db: DbSession,
    storage: DirectoryStorage,
    video: Video,
    output: Path | None,
    source: Path,
    elapsed: float,
    signature: str,
    notes: list[str] | None = None,
) -> None:
    """The exported file becomes the video's MP4; with no `output` (texts and music removed) the sent file does.
    `notes` are what the export could not do ("Hiệu ứng" that was skipped), shown with the file's own findings."""
    path = output or source
    info, checks = inspect(path)
    checks += [{"label": "Hiệu ứng", "status": "warn", "detail": note} for note in notes or []]
    source_key = video.source_mp4["storage_key"]
    old_mp4, old_thumbnail = video.mp4_key, video.thumbnail_key
    if output is None:
        key = source_key
    else:
        key = new_key(video.id, "video", "mp4")
        storage.save_file(key, output)
    video.mp4_key, video.mp4_seconds, video.render_seconds = key, info["duration_s"], round(elapsed, 1)
    video.media_info, video.qc = info, _qc(checks)
    video.rendered_signature, video.rendered_at = signature, datetime.now(UTC)
    _set_thumbnail(storage, video, path, 1, info["duration_s"])
    db.commit()
    # The old MP4 stays playable until the new one is committed; the sent file always stays.
    if old_mp4 and old_mp4 not in (key, source_key):
        storage.delete(old_mp4)
    if old_thumbnail and old_thumbnail != video.thumbnail_key:
        storage.delete(old_thumbnail)


def _posted(db: DbSession, video: Video) -> bool:
    return (
        db.scalar(
            select(Publication.id).where(Publication.video_id == video.id, Publication.status == "published").limit(1)
        )
        is not None
    )


def warnings(db: DbSession, video: Video) -> list[str]:
    """What the sender should know and nothing stops: the file's soft findings and banned words in what a post says."""
    found = [check["detail"] for check in (video.qc or {}).get("checks", []) if check.get("status") != "pass"]
    words = knowledge.banned_words(db, video)
    for field, text in (
        ("tiêu đề", video.name or ""),
        ("caption", video.caption),
        ("bình luận ghim", video.pinned_survey),
    ):
        found += [f"Có từ cấm trong {field}: “{word}”" for word in banned_hits(text, words)]
    return found


def save_temp(data: bytes) -> tuple[tempfile.TemporaryDirectory, Path]:
    folder = tempfile.TemporaryDirectory(prefix="reels_upload_")
    path = Path(folder.name) / f"file-{secrets.token_hex(4)}.mp4"
    path.write_bytes(data)
    return folder, path
