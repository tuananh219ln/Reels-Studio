"""Video state shared by the api routes and the worker: locking, status, payloads, thumbnail."""

import hashlib
import json
import re
import secrets
import unicodedata
from dataclasses import asdict
from datetime import UTC, date, datetime
from pathlib import Path

from PIL import Image, ImageOps
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import object_session

from reels_render.blur import blur_image
from reels_render.errors import FFmpegError
from reels_render.ffmpeg import audio_seconds, find_tools
from reels_render.framing import COVER
from reels_render.inset import AUTO, AUTO_CROP, MANUAL, MAX_ENLARGE, InsetPlan, plan_inset
from reels_render.layers import HALF, HALF_HEIGHT_DEFAULT, HALF_X, half_height, half_y, is_card, is_half
from reels_render.layout import LOGO_TOP_MIN, logo_box
from reels_render.markup import MarkupError, parse_scene_text
from reels_render.options import RenderOptions
from reels_render.pc_text import PAD
from reels_render.textbox import FRAME_HEIGHT, FRAME_WIDTH
from reels_render.tiers import (
    SCENE_CENTRE_LOW,
    SCENE_MAX_CHARS,
    SCENE_MAX_SUB_WORDS,
    TITLE_MAX_CHARS,
    parse_scene,
    parse_title,
    scene_problems,
    title_problems,
)
from reels_render.timeline import VOICE_LEAD, VOICE_TAIL, fit_seconds

from . import (
    affiliate,
    analytics,
    brands,
    buildpc_compat,
    competitors,
    facebook,
    fanpages,
    hashtags,
    knowledge,
    llm,
    media_cleanup,
    metrics,
    pinned,
    plans,
    post_comments,
    qc,
    qc_config,
    sansale,
    youtube_claims,
)
from .clips import ClipError, frame_at
from .errors import ApiError
from .frames import (
    captioned,
    is_framed,
    photo_blurry,
    photo_size,
    plan_photo,
    text_height,
    text_rect,
    thumbnail_bytes,
    tiered,
)
from .models import (
    ACTIVE_JOB_STATUSES,
    Fanpage,
    Job,
    KnowledgeTopic,
    PageQueueItem,
    PostMetrics,
    Publication,
    Scene,
    SceneLayer,
    SceneSound,
    TopicPlanItem,
    User,
    Video,
    VideoAffiliateProduct,
    VideoNote,
    VideoReference,
)
from .script_rules import MAX_SECONDS as MAX_SCENE_SECONDS
from .script_rules import MIN_SECONDS as MIN_SCENE_SECONDS
from .script_rules import Checks, Issue, SceneInput, check_script, plain_title, text_problem
from .sessions import now
from .storage import DirectoryStorage, get_storage
from .tts import voice_signature
from .video_options import (
    effective,
    look_signature,
    preview_look,
    render_options,
    scene_voice,
    text_case,
    text_font,
    text_hold,
    text_size,
    voice_id,
    voice_pause,
    voice_speed,
)

STATUS_LABELS = {
    "draft": "Nháp",
    "queued": "Chờ",
    "writing": "Đang viết",
    "imaging": "Đang tạo ảnh",
    "editing": "Đang sửa ảnh",
    "finding": "Đang tìm ảnh",
    "voicing": "Đang tạo giọng",
    "rendering": "Đang render",
    "publishing": "Đang đăng",
    "unpublishing": "Đang gỡ bài",
    "checking": "Đang kiểm tra bài",
    "done": "Xong",
    "failed": "Lỗi",
}
# How a video is built (Video.mode): each scene over its own photo or clip, or one backdrop ("Video xuyên suốt").
MODES = {"slides": "Slide ảnh", "single": "Video xuyên suốt", "buildpc": "Săn Sale Build PC"}
# A video of this mode is made from an episode's data (buildpc.py) and is chosen per video, never by a group's switch
# and never switched to or from.
EPISODE_MODE = "buildpc"
# A topic group's "Kiểu video" (KnowledgeTopic.video_mode): one of MODES, or by turns on the Vietnam calendar day.
ALTERNATE = "alternate"
GROUP_VIDEO_MODES = {
    **{k: v for k, v in MODES.items() if k != EPISODE_MODE},
    ALTERNATE: "Xen kẽ theo ngày (ngày lẻ: xuyên suốt, ngày chẵn: slide)",
}
PHOTO_LAYER_MISSING = "Cảnh có ảnh món nhưng chưa có ảnh: chọn ảnh cho cảnh hoặc tắt ảnh món"
HALF_PHOTO_MISSING = "Cảnh có ảnh chèn nhưng chưa có ảnh: chọn ảnh cho cảnh hoặc xoá ảnh chèn"
CARD_PHOTO_MISSING = "Cảnh có thẻ nhưng thẻ chưa có ảnh: gắn lại ảnh thẻ hoặc xoá thẻ"
# A new photo layer ("Ảnh món"): medium, for the whole scene (the render stops it at the scene's end), on the left or
# the right of the frame by turns from one photo to the next, a little above the middle, coming up from below.
PHOTO_LAYER_X = (367, 713)
PHOTO_LAYER_Y = 835
PHOTO_LAYER_SECONDS = 60


def half_layer() -> SceneLayer:
    """An inset photo ("Ảnh chèn") laid out across the frame under the text (2026-11-29), for the whole scene, showing
    its scene's photo until it has its own: what turning "Ảnh chèn" on gives a scene, and what a "Video xuyên suốt"
    script gives a scene that names a dish (owner's choice, 2026-11-09: such a video uses only inset photos). Its
    `y` and `height` are the square it goes back to without that layout, flush with the bottom edge."""
    return SceneLayer(
        position=1,
        kind="photo",
        text="",
        sticker="",
        start=0,
        seconds=PHOTO_LAYER_SECONDS,
        x=HALF_X,
        y=half_y(FRAME_HEIGHT, HALF_HEIGHT_DEFAULT),
        height=HALF_HEIGHT_DEFAULT,
        size="medium",
        style=HALF,
        animation="none",
        inset_layout=AUTO,
    )


def photo_layer(photos_before: int) -> SceneLayer:
    """A new photo layer for a scene that comes after `photos_before` scenes with one."""
    return SceneLayer(
        position=1,
        kind="photo",
        text="",
        sticker="",
        start=0,
        seconds=PHOTO_LAYER_SECONDS,
        x=PHOTO_LAYER_X[photos_before % 2],
        y=PHOTO_LAYER_Y,
        size="medium",
        style="rounded",
        animation="slide_up",
    )


JOB_KINDS = {
    "script": "Viết kịch bản",
    "clone": "Nhân bản",
    "render": "Render",
    "sansale_render": "Render",
    "publish": "Đăng Facebook",
    "unpublish": "Gỡ bài Facebook",
    "check": "Kiểm tra bài Facebook",
    "image": "Tạo ảnh AI",
    "image_edit": "Sửa ảnh",
    "image_marks": "Tìm chữ/logo trên ảnh",
    "photos": "Tự tìm ảnh",
    "voice": "Tạo giọng thật",
    "plan": "Tạo kế hoạch 30 ngày",
    "text_look": "AI gợi ý kiểu chữ",
    "script_split": "AI chia cảnh từ lời đọc",
    "learn": "Học từ video mẫu",
    "revise": "AI sửa theo góp ý",
    "rework": "Nâng cấp kịch bản và tư liệu",
    "article_caption": "Viết bài viết",
    "article_image": "Tạo ảnh AI cho bài viết",
    "slot_comments": "Tạo bình luận ghim",
    "motion": "Cảnh động",
    "tiktok_publish": "Đăng TikTok",
    "youtube_publish": "Tải lên YouTube",
    "ig_publish": "Đăng Instagram",
}
# What a post can still be cancelled or deleted from; `cancelled` and `deleted` are final.
LIVE_POST_STATUSES = ("scheduled", "published")
OPEN_POST_STATUSES = ("pending", *LIVE_POST_STATUSES)
# A line of on-screen text read aloud already pauses after one of these.
PAUSE_ENDS = (".", "!", "?", "…", ":", ",", ";")
# "2." or "2)" before a scene's text: read as "hai chấm". "2.5 lít" is a quantity, not a number in a list.
LIST_NUMBER = re.compile(r"^\s*\d+[.)](?!\d)\s*")


def new_key(video_id: int, name: str, extension: str) -> str:
    """Server-generated, unique per version, so browsers never show a cached old file."""
    return f"videos/{video_id}/{name}-{secrets.token_hex(6)}.{extension}"


def drop_original(scene: Scene) -> str | None:
    """The photo kept from before "Sửa ảnh" (image_edit.py), forgotten when the scene gets another photo or a clip or
    loses its photo: the caller deletes the returned file with the ones it replaces. Where the square was cut
    ("Khung ảnh") belongs to the old photo too."""
    key, scene.image_original_key = scene.image_original_key, None
    scene.image_crop_offset = None
    return key


def blur_of(scene: Scene) -> list:
    """The boxes "Làm mờ vùng" blurs on the scene's clip, while the scene still shows the clip they were drawn on."""
    blur = scene.video_blur or {}
    return (blur.get("boxes") or []) if scene.video_key and blur.get("key") == scene.video_key else []


def marks_of(scene: Scene) -> list | None:
    """The boxes "Tìm chữ/logo tự động" found, while the scene still shows the photo they were found on."""
    marks = scene.image_marks or {}
    return marks.get("boxes") if scene.image_key and marks.get("key") == scene.image_key else None


def video_not_found() -> ApiError:
    return ApiError(404, "video_not_found", "Không tìm thấy video (có thể đã bị xóa)")


def scene_deleted() -> ApiError:
    return ApiError(404, "scene_deleted", "Cảnh này đã bị xóa")


def active_job(db: DbSession, video_id: int) -> Job | None:
    return db.scalar(select(Job).where(Job.video_id == video_id, Job.status.in_(ACTIVE_JOB_STATUSES)))


def lock_video(db: DbSession, video_id: int) -> Video:
    """Row-lock the video: every change and every new job for one video happens one after another."""
    video = db.scalar(
        select(Video).where(Video.id == video_id).with_for_update().execution_options(populate_existing=True)
    )
    if video is None:
        raise video_not_found()
    return video


def ensure_unlocked(db: DbSession, video: Video) -> None:
    job = active_job(db, video.id)
    if job is None:
        return
    if job.kind in ("render", "sansale_render"):
        raise ApiError(409, "video_locked", "Video đang render, chưa lưu")
    if job.kind == "publish":
        raise ApiError(409, "video_locked", "Video đang đăng lên Facebook, chưa lưu")
    if job.kind == "unpublish":
        raise ApiError(409, "video_locked", "Video đang gỡ bài trên Facebook, chưa lưu")
    if job.kind == "check":
        raise ApiError(409, "video_locked", "Video đang kiểm tra bài trên Facebook, chưa lưu")
    if job.kind == "tiktok_publish":
        raise ApiError(409, "video_locked", "Video đang đăng lên TikTok, chưa lưu")
    if job.kind == "youtube_publish":
        raise ApiError(409, "video_locked", "Video đang tải lên YouTube, chưa lưu")
    if job.kind == "ig_publish":
        raise ApiError(409, "video_locked", "Video đang đăng lên Instagram, chưa lưu")
    if job.kind == "voice":
        raise ApiError(409, "video_locked", "Video đang tạo giọng đọc, chưa lưu")
    if job.kind == "revise":
        raise ApiError(409, "video_locked", "AI đang sửa video theo góp ý, chưa lưu")
    raise ApiError(409, "video_locked", "Video đang viết kịch bản, chưa lưu")


def lock_scene(db: DbSession, scene_id: int) -> tuple[Video, Scene]:
    """Lock the scene's video, then re-read the scene: a teammate may have deleted it meanwhile."""
    video_id = db.scalar(select(Scene.video_id).where(Scene.id == scene_id))
    if video_id is None:
        raise scene_deleted()
    video = lock_video(db, video_id)
    scene = db.scalar(select(Scene).where(Scene.id == scene_id).execution_options(populate_existing=True))
    if scene is None:
        raise scene_deleted()
    return video, scene


def split_scenes(db: DbSession, video: Video) -> tuple[Scene | None, list[Scene]]:
    rows = db.scalars(
        select(Scene)
        .where(Scene.video_id == video.id)
        .order_by(Scene.position, Scene.id)
        .execution_options(populate_existing=True)
    ).all()
    title = next((scene for scene in rows if scene.is_title), None)
    return title, [scene for scene in rows if not scene.is_title]


def screen_speech(scene: Scene) -> str:
    """The on-screen text as it is read when a scene has no voice text: the title whole; a content scene without its
    list number, each line its own sentence, so the dish and its benefit do not run together."""
    if scene.is_title:
        return plain_title(scene.text)
    lines = [plain_title(line) for line in LIST_NUMBER.sub("", scene.text.replace("*", "")).splitlines()]
    return " ".join(line if line.endswith(PAUSE_ENDS) else f"{line}." for line in lines if line)


def scene_name(scene: Scene) -> str:
    """What a content scene is about: the first line of its on-screen text, without its list number or marks
    ("Rau muống" of "Rau muống / Khoảng 3 tuần cắt ngọn")."""
    if scene.is_title:
        return ""
    lines = LIST_NUMBER.sub("", scene.text.replace("*", "")).strip().splitlines()
    return plain_title(lines[0]).rstrip(".,:;!?…").strip() if lines else ""


def pause_after_name(voice: str, name: str) -> str:
    """A voice text that opens with the scene's name gets a comma after it when nothing marks the pause, so the
    narration says "Rau muống, ngâm hạt…" instead of running the name into the sentence."""
    if not name or not voice.casefold().startswith(name.casefold()):
        return voice
    rest = voice[len(name) :]
    if not rest or not rest[0].isspace() or rest.lstrip()[:1] in (*PAUSE_ENDS, "-", "–", "—"):
        return voice
    # The case is kept: the voice reads "Ngâm" and "ngâm" alike, and a name such as "Phú Quốc" must stay as written.
    return f"{voice[: len(name)]}, {rest.lstrip()}"


def spoken(video: Video, scene: Scene) -> str:
    """The narration this scene gets in the next render: its voice text (with a pause after the scene's name), else
    its on-screen text; empty when it has neither or the video's narration is off."""
    if not video.voice_enabled:
        return ""
    if scene.voice_text.strip():
        return pause_after_name(scene.voice_text, scene_name(scene))
    return screen_speech(scene)


def group_video_mode(group: KnowledgeTopic, on: date | None = None) -> str:
    """The mode the group's new videos take on `on` (today in Vietnam by default): its switch, or for "Xen kẽ theo
    ngày" a backdrop video ("single") on odd calendar days and slides on even ones. A group never set: slides."""
    mode = group.video_mode or "slides"
    if mode != ALTERNATE:
        return mode
    day = on or plans.today()
    return "single" if day.day % 2 else "slides"


def resolve_video_mode(chosen: str | None, group: KnowledgeTopic, on: date | None = None) -> str:
    """A new video's mode, decided in one place for every way a video is made (videos.start_video): the one asked for
    this video, else its group's switch."""
    return chosen or group_video_mode(group, on)


def is_backdrop(video: Video) -> bool:
    """ "Video xuyên suốt": the title scene's photo or clip runs under every scene."""
    return video.mode == "single"


def auto_seconds(voice_seconds: float, pause: float = VOICE_TAIL) -> float:
    """A scene's seconds when they follow its narration: the narration, the lead-in before it and the pause after
    it (the video's "Nghỉ sau lời đọc", voice_pause), in tenths, within the 1–10 seconds a scene may be set to. A
    longer narration still lengthens the scene at render (fit_seconds)."""
    return min(MAX_SCENE_SECONDS, max(MIN_SCENE_SECONDS, fit_seconds(0, voice_seconds, pause)))


def follow_narration(video: Video, scenes: list[Scene]) -> None:
    """Every scene whose seconds follow its narration ("Tự khớp lời đọc") takes the seconds of the narration it
    has, after the video's pause changed."""
    for scene in scenes:
        made = made_voice_seconds(video, scene)
        if scene.seconds_auto and made is not None:
            scene.seconds = auto_seconds(made, voice_pause(video))


def made_voice_seconds(video: Video, scene: Scene) -> float | None:
    """Length of the stored narration when it was made from the current voice text, voice and model, or when it is
    an uploaded file (is_custom_voice), which stands whatever the text and voice: only removing it lets a voice job
    read the scene again."""
    text = spoken(video, scene)
    if not text or not scene.voice_key:
        return None
    if not is_custom_voice(scene) and scene.voice_signature != voice_signature(text, *_voice(video, scene)):
        return None
    return scene.voice_seconds


# The signature of an uploaded narration (docs/specs/custom-scene-voice-upload): "custom:" and a hash of the file,
# cut to fit `scenes.voice_signature` (64), so another file changes the render's fingerprint.
CUSTOM_VOICE = "custom:"
MAX_VOICE_BYTES = 20 * 1024 * 1024


def is_custom_voice(scene: Scene) -> bool:
    """The scene reads an MP3 a member uploaded, not one a voice service made."""
    return bool(scene.voice_key) and (scene.voice_signature or "").startswith(CUSTOM_VOICE)


def narration_signature(video: Video, scene: Scene) -> str | None:
    """What the scene's narration adds to the render's fingerprint: the uploaded file's signature, else the one of
    the narration a voice service would make (unchanged, so MP4s rendered before uploads existed stay current)."""
    text = spoken(video, scene)
    if not text:
        return None
    if is_custom_voice(scene):
        return scene.voice_signature
    return voice_signature(text, *_voice(video, scene))


def set_custom_voice(
    db: DbSession, storage: DirectoryStorage, video: Video, scene: Scene, data: bytes, name: str
) -> str | None:
    """Store an uploaded MP3 as the scene's narration, with its length read by ffprobe; the scene's seconds follow it
    when they follow the narration. The voice text is left as it is: captions are timed from it over the file's
    length. Returns the file it replaces, for the caller to delete once committed."""
    key = new_key(video.id, f"voice-{scene.id}", "mp3")
    storage.save_bytes(key, data)
    try:
        seconds = audio_seconds(find_tools().ffprobe, storage.path(key))
    except FFmpegError:
        seconds = None
    if not seconds:
        storage.delete(key)
        raise ApiError(415, "invalid_voice", "Không đọc được độ dài file giọng đọc: hãy xuất lại file MP3")
    old = scene.voice_key
    scene.voice_key, scene.voice_seconds, scene.voice_name = key, seconds, name
    scene.voice_words = None
    scene.voice_signature = CUSTOM_VOICE + hashlib.sha256(data).hexdigest()[: 64 - len(CUSTOM_VOICE)]
    if scene.seconds_auto:
        scene.seconds = auto_seconds(seconds, voice_pause(video))
    return old if old != key else None


def remove_custom_voice(scene: Scene) -> str | None:
    """Forget the scene's uploaded narration: the next voice job or render reads its voice text again. Returns the
    file to delete once committed; None when the scene had no uploaded file."""
    if not is_custom_voice(scene):
        return None
    old = scene.voice_key
    scene.voice_key = scene.voice_signature = scene.voice_seconds = scene.voice_name = scene.voice_words = None
    return old


def scene_marks(video: Video, title: Scene | None, scenes: list[Scene]) -> list[dict]:
    """Where each scene starts and ends in a render of the current scenes, in seconds: each lasts its fitted seconds,
    as in the render's timeline, whose crossfades straddle the boundaries without changing them."""
    marks, start = [], 0.0
    for index, scene in enumerate([title, *scenes] if title else scenes):
        end = start + fit_seconds(scene.seconds, made_voice_seconds(video, scene))
        label = "Tiêu đề" if scene.is_title else f"Cảnh {index if title else index + 1}"
        marks.append({"label": label, "start": round(start, 2), "end": round(end, 2)})
        start = end
    return marks


def _voice(video: Video, scene: Scene | None = None) -> tuple[str, float]:
    """The voice and speed a scene's narration is made with; without a scene, the video's own voice."""
    return (scene_voice(video, scene) if scene is not None else voice_id(video)), voice_speed(video)


def text_position(video: Video, scene: Scene) -> list[int] | None:
    """Where the scene's text box goes (its centre): its own place, else the video's place for its kind (the title's
    `title_text_position`, the content scenes' `text_position`), else None (where the template puts it). The title's
    video-wide place keeps it centred across, as a place dragged on it does."""
    if scene.text_x is not None and scene.text_y is not None:
        return [scene.text_x, scene.text_y]
    if scene.is_title:
        position = effective(video)["title_text_position"]
        return [FRAME_WIDTH // 2, position[1]] if position else None
    return effective(video)["text_position"] or clear_of_pictures(video, scene)


def framable(video: Video, scene: Scene) -> bool:
    """A content scene's photo on a slide video, which "Khung ảnh" frames (reels_render.framing). The title (the
    cover) and a backdrop video's photo always fill the frame."""
    return not scene.is_title and not is_backdrop(video) and bool(scene.image_key) and not scene.video_key


def photo_fit(video: Video, scene: Scene) -> str:
    """The scene's "image_fit" for the render: its own, "auto" when none was chosen, "cover" when it is not framed."""
    return (scene.image_fit or "auto") if framable(video, scene) else COVER


def text_reserve(storage: DirectoryStorage, video: Video, scenes: list[Scene]) -> int | None:
    """The tallest text box among the video's scenes whose photo is laid over its blurred copy: every such photo starts
    on one line below it (reels_render.framing), as the render works it out. None when no scene has one."""
    options = render_options(video)
    heights = [
        text_height(scene.text, False, options, scene is scenes[-1])
        for scene in scenes
        if framable(video, scene)
        and storage.exists(scene.image_key)
        and is_framed(storage.path(scene.image_key), photo_fit(video, scene))
    ]
    return max(heights, default=0) or None


def photo_framing(
    storage: DirectoryStorage, video: Video, scene: Scene, centre: object = "placed", reserve: int | None = None
):
    """How the render frames the scene's photo and the photo's size (frames.plan_photo), with the text where it is
    placed (or at `centre`) and the video's tallest `reserve`; None when it is not framed or its file is not there."""
    fit = photo_fit(video, scene)
    if fit == COVER or not storage.exists(scene.image_key):
        return None
    return plan_photo(
        storage.path(scene.image_key),
        fit,
        scene.text,
        False,
        render_options(video),
        text_position(video, scene) if centre == "placed" else centre,
        scene.image_crop_offset,
        reserve,
    )


def blurry_photo(storage: DirectoryStorage, video: Video, scene: Scene) -> bool:
    """ "Ảnh mờ, nên thay ảnh khác" on a framed photo ("Khung ảnh", the spec's quality check): measured once per photo."""
    return framable(video, scene) and storage.exists(scene.image_key) and photo_blurry(storage.path(scene.image_key))


def frame_payload(video: Video, scene: Scene, reserve: int | None = None) -> dict | None:
    """ "Khung ảnh" for the scene's card: what was chosen (`fit`, None: "Tự động"), what the render does (`kind`), the
    photo's `shape`, where the square is cut (`offset`), and where the text goes when nobody placed it (`text_at`).
    None for a scene that is not framed."""
    if not framable(video, scene):
        return None
    planned = photo_framing(get_storage(), video, scene, centre=None, reserve=reserve)
    framing, shape = planned if planned else (None, None)
    return {
        "fit": scene.image_fit,
        "kind": framing.kind if framing else COVER,
        "shape": list(shape) if shape else None,
        "offset": scene.image_crop_offset,
        "text_at": list(framing.text_centre) if framing and framing.text_centre else None,
    }


# The room a content scene's text needs under its top place (about two lines of a box) before a picture laid on the
# scene counts as clear of it; the page's window works it out the same way (PlaceModal.tsx).
INSET_CLEAR = 300


def clear_of_pictures(video: Video, scene: Scene) -> list[int] | None:
    """Where a content scene's text goes when nobody placed it (its own, the video's) and a picture laid on the scene
    reaches up to the text's usual place at the top: a card ("Thẻ", hung from its top edge) or an inset photo over a
    backdrop. The text then goes to the bottom (the render keeps it above the captions' floor); else None, the top.
    Never moved once a member chose a place: moving the picture does not touch a place that is set."""
    tops = [layer.y for layer in scene.layers if is_card_layer(layer)]
    inset = next((layer for layer in scene.layers if is_half_layer(layer)), None)
    # One laid out across the frame goes under the text wherever that is, so it never moves the text.
    if inset is not None and is_backdrop(video) and not is_placed(video, scene, inset):
        tops.append(inset.y - half_height(inset.height) // 2)
    floor = render_options(video).profile.text_top_min + INSET_CLEAR
    return [FRAME_WIDTH // 2, FRAME_HEIGHT] if any(top < floor for top in tops) else None


def signed_position(video: Video, scene: Scene) -> list[int] | None:
    """The text's place as the MP4's fingerprint holds it: the one a member chose, else what the inset photo's rule gave
    before the safe layout (2026-11-28). Kept so, an MP4 rendered before it, with nothing changed since, is not marked
    outdated; where the pictures are is in the fingerprint with the scene's layers."""
    own = scene.text_x is not None and scene.text_y is not None
    if own or scene.is_title or effective(video)["text_position"]:
        return text_position(video, scene)
    inset = next((layer for layer in scene.layers if is_half_layer(layer)), None)
    if inset is None or not is_backdrop(video) or is_placed(video, scene, inset):
        return None
    if inset.y - half_height(inset.height) // 2 <= 0:
        return None
    return [FRAME_WIDTH // 2, 0]


LAYER_FIELDS = ("kind", "text", "sticker", "start", "seconds", "x", "y", "size", "style", "animation", "height")
# An inset photo's full-width layout (SceneLayer's columns, reels_render.inset).
INSET_FIELDS = (
    "inset_layout",
    "inset_width_pct",
    "inset_gap_px",
    "inset_fit",
    "inset_crop_pct",
    "inset_top_px",
)


def layer_fields(layer: SceneLayer) -> dict:
    """A layer as the render script and the studio read it (reels_render.layers.Layer); a photo layer's photo (its
    scene's own, or a half-frame photo's own) is added by the render job."""
    return {field: getattr(layer, field) for field in LAYER_FIELDS}


def is_half_layer(layer: SceneLayer) -> bool:
    """ "Ảnh chèn nửa khung" (reels_render.layers.HALF): a photo of its own across half the frame."""
    return is_half(layer.kind, layer.style)


def is_card_layer(layer: SceneLayer) -> bool:
    """ "Thẻ" (reels_render.layers.CARD): a screenshot card of its own, whole, hung from its top edge."""
    return is_card(layer.kind, layer.style)


def layer_photo_key(layer: SceneLayer) -> str | None:
    """The photo a photo layer shows: a half-frame photo's own, else its scene's (as "Ảnh món" always does): the one a
    "Video xuyên suốt" script gives a scene that names a dish has none of its own until a member picks one. A card
    shows only its own."""
    if layer.kind != "photo":
        return None
    if is_card_layer(layer):
        return layer.image_key
    return (layer.image_key if is_half_layer(layer) else None) or layer.scene.image_key


def is_last_scene(scene: Scene) -> bool:
    """The scene is its video's last content scene (the call to action); False for one not in the database."""
    session = object_session(scene)
    if session is None or scene.is_title:
        return False
    later = (Scene.position > scene.position) | ((Scene.position == scene.position) & (Scene.id > scene.id))
    query = select(Scene.id).where(Scene.video_id == scene.video_id, Scene.is_title.is_(False), later)
    return session.scalar(query.limit(1)) is None


def is_placed(video: Video, scene: Scene, layer: SceneLayer) -> bool:
    """The render lays this inset photo out across the frame under the scene's text (reels_render.inset): it has a
    layout, the video is a "Video xuyên suốt", and the scene is not the title."""
    return is_half_layer(layer) and layer.inset_layout is not None and is_backdrop(video) and not scene.is_title


def inset_fields(video: Video, scene: Scene, layer: SceneLayer) -> dict:
    """A laid-out inset photo's values as the render script reads them, the video's filled in; {} for every other
    layer, so earlier MP4s' fingerprints stay."""
    if not is_placed(video, scene, layer):
        return {}
    values = effective(video)
    fields = {
        "inset_layout": layer.inset_layout,
        "inset_width_pct": layer.inset_width_pct or values["inset_width_pct"],
        "inset_gap_px": values["inset_gap_px"] if layer.inset_gap_px is None else layer.inset_gap_px,
        "inset_fit": layer.inset_fit or AUTO_CROP,
    }
    if layer.inset_crop_pct is not None:
        fields["inset_crop_pct"] = layer.inset_crop_pct
    if layer.inset_layout == MANUAL:
        fields["inset_top_px"] = layer.inset_top_px
    return fields


def inset_text_bottom(video: Video, scene: Scene) -> int:
    """Where the scene's text box ends as the render draws it, which a laid-out inset photo goes under; 0 without text
    (or with "Cộng dồn" captions in its place)."""
    options = render_options(video)
    # The last scene keeps its own text box where the others show "Cộng dồn" captions or the compact text.
    last = is_last_scene(scene)
    if captioned(options, False, last, spoken(video, scene)):
        return 0
    position = text_position(video, scene)
    where = tuple(position) if position else None
    rect = text_rect(scene.text, False, options, where, last, scene.text_zone)
    return rect[3] if rect else 0


def inset_plan(storage: DirectoryStorage, video: Video, scene: Scene, layer: SceneLayer) -> InsetPlan | None:
    """Where the render puts a laid-out inset photo (reels_render.inset); None for any other layer or while its photo is
    not there."""
    fields = inset_fields(video, scene, layer)
    key = layer_photo_key(layer)
    if not fields or not key or not storage.exists(key):
        return None
    size = photo_size(storage.path(key))
    if size is None:
        return None
    return plan_inset(
        *size,
        inset_text_bottom(video, scene),
        fields["inset_gap_px"],
        fields["inset_width_pct"],
        fields["inset_fit"],
        fields.get("inset_crop_pct"),
        fields.get("inset_top_px"),
    )


INSET_NO_ROOM = "Ảnh chèn không đủ chỗ dưới chữ: kéo chữ lên cao hơn hoặc giảm “Lề trên/dưới”"
INSET_TOO_LOW = "Ảnh chèn đặt tay quá thấp nên bị thu nhỏ: kéo ảnh lên cao hơn hoặc bấm “Vị trí gốc”"
INSET_ENLARGED = "Ảnh chèn bị phóng to hơn 2 lần, bản render sẽ mờ: nên thay ảnh lớn hơn"


def inset_warnings(video: Video, scenes: list[Scene]) -> list[Issue]:
    """Yellow warnings for the laid-out inset photos: no room for one, or one shown too far enlarged."""
    if not is_backdrop(video):
        return []
    storage = get_storage()
    warnings = []
    for scene in scenes:
        for layer in scene.layers:
            if (plan := inset_plan(storage, video, scene, layer)) is None:
                continue
            if plan.tight:
                message = INSET_TOO_LOW if layer.inset_layout == MANUAL else INSET_NO_ROOM
                warnings.append(Issue(message, scene.id, "image"))
            if plan.enlarged > MAX_ENLARGE:
                warnings.append(Issue(INSET_ENLARGED, scene.id, "image"))
    return warnings


def inset_payload(video: Video, scene: Scene, layer: SceneLayer) -> dict | None:
    """What the page needs to show a laid-out inset photo and to work out its place while something is dragged; None for
    a layer that is not laid out. `photo` and `box` are null while the photo is not there."""
    fields = inset_fields(video, scene, layer)
    if not fields:
        return None
    storage = get_storage()
    plan = inset_plan(storage, video, scene, layer)
    key = layer_photo_key(layer)
    size = photo_size(storage.path(key)) if plan else None
    return {
        "width_pct": fields["inset_width_pct"],
        "gap_px": fields["inset_gap_px"],
        "fit": fields["inset_fit"],
        "text_bottom": inset_text_bottom(video, scene),
        "photo": list(size) if size else None,
        "photo_url": f"/api/layers/{layer.id}/photo?v={_version(key)}" if plan else None,
        "box": [plan.left, plan.top, plan.width, plan.height] if plan else None,
        "case": plan.case if plan else None,
    }


def reveal_steps(video: Video, scene: Scene) -> list[dict]:
    """When each part of the scene's card comes in ("Hiện dần"), in seconds into the scene, with the fraction of the
    card's height shown from then on. The narration is one MP3 with no word timings, so a part comes in when the
    narration has read the words before it, at the same pace throughout: its share of the narration's length after
    the voice lead. Without narration yet (or with it off) the parts share the scene's seconds the same way. The
    first part shows from the scene's start. Each step carries its part's words read (`text`, "" for parts saved
    before they were kept), for the studio to show the parts again. Empty when the card shows whole."""
    parts = (scene.reveal or {}).get("parts") or []
    if not parts:
        return []
    words = [max(1, int(part.get("words") or 0)) for part in parts]
    total = sum(words)
    made = made_voice_seconds(video, scene) if video.voice_enabled else None
    lead, length = (VOICE_LEAD, made) if made is not None else (0.0, scene.seconds)
    steps, before = [], 0
    for part, count in zip(parts, words, strict=True):
        start = 0.0 if not steps else round(lead + length * before / total, 2)
        steps.append({"start": start, "until": part["until"], "text": part.get("text", "")})
        before += count
    return steps


def _own_photo(layer: SceneLayer) -> dict:
    return {"image_key": layer.image_key} if layer.image_key else {}


def drawn_layers(video: Video, scene: Scene) -> list[SceneLayer]:
    """The layers the render lays over the scene: photo layers ("Ảnh món") only over a backdrop; on a slide video
    they are kept for switching back, and not drawn; so are half-frame photos (2026-11-09: only over a backdrop). A
    card ("Thẻ") is drawn on either."""
    return [layer for layer in scene.layers if layer.kind != "photo" or is_backdrop(video) or is_card_layer(layer)]


def layer_payload(layer: SceneLayer, case: str = "upper", video: Video | None = None) -> dict:
    # Its picture changes only with what is drawn, not with where or when it shows; a photo layer's with its photo, a
    # text layer's with the letter case it is drawn in (the scenes' "Dạng chữ"; capitals keep the earlier addresses).
    photo = layer_photo_key(layer)
    kept = [case] if layer.kind == "text" and case != "upper" else []
    inset = inset_payload(video, layer.scene, layer) if video is not None and is_half_layer(layer) else None
    if inset is not None:
        # A laid-out inset photo's picture follows the size it is given and the part of the photo it shows.
        kept += [str(inset["box"]), str(inset["fit"]), str(layer.inset_crop_pct)]
    elif is_half_layer(layer) or is_card_layer(layer):
        # An inset photo's or a card's size changes its picture; its place does not.
        kept += [str(layer.height)]
    look = _version(layer.kind, layer.text, layer.sticker, layer.size, layer.style, *([photo] if photo else []), *kept)
    # A half-frame photo says whether its photo is its own or its scene's, so the card shows where to choose it.
    own = {"own_image": bool(layer.image_key)} if is_half_layer(layer) else {}
    if is_half_layer(layer):
        # As saved (null: the default), and what the render does with them (null: the square).
        own |= {name: getattr(layer, name) for name in INSET_FIELDS} | {"inset": inset}
    # A card shown part by part: when each part comes in (reveal_steps), for the preview to play it as the render does.
    reveal = {"reveal": reveal_steps(video, layer.scene)} if video is not None and is_card_layer(layer) else {}
    return {
        "id": layer.id,
        **layer_fields(layer),
        **own,
        **reveal,
        "image_url": f"/api/layers/{layer.id}/image.png?v={look}",
    }


AUTO_TITLE_REVEAL = "auto_title_reveal"  # SceneSound.origin of the title motion's ting (title_motion.sync_title_sfx)
TING_GAIN_DB = -3.0  # the render plays each of those 3 dB under their "soft" level, so seven in a row do not pile up


def sound_fields(sound: SceneSound) -> dict:
    """A sound effect as the render script reads it (reels_render.sounds.SceneSound)."""
    fields = {"sound": sound.sound, "start": sound.start, "volume": sound.volume}
    if sound.origin == AUTO_TITLE_REVEAL:
        fields["gain_db"] = TING_GAIN_DB
    return fields


def sound_payload(sound: SceneSound) -> dict:
    return {
        "id": sound.id,
        **sound_fields(sound),
        "origin": sound.origin,
        "slot_index": sound.slot_index,
        "url": f"/api/sounds/library/{sound.sound}.mp3",
    }


def effects_of(video: Video) -> list | None:
    """The video's "Hiệu ứng" (reels_render.grade) as they join an upload's fingerprint; None while all are off, so
    uploads exported before they existed stay current."""
    options = render_options(video)
    if not options.graded:
        return None
    return [options.color_look, options.auto_brightness, options.normalize_scenes, options.grain, options.vignette]


def upload_edits(video: Video) -> dict:
    """What a member added over an "MP4 tải lên" (upload_mp4.py): its texts with the look they are drawn in (the
    video's title look), and the music; empty while there is neither."""
    source = video.source_mp4 or {}
    edits: dict = {}
    effects = effects_of(video)
    if effects:
        edits["effects"] = effects
    if source.get("texts"):
        options = render_options(video)
        look = [asdict(options.title_palette()), options.title_text_size, options.title_text_case]
        edits |= {"texts": source["texts"], "look": [*look, options.text_font, options.layout_profile]}
    if video.music_key:
        edits["music"] = [video.music_key, video.music_volume, float(video.music_start or 0)]
    return edits


def upload_signature(video: Video, edits: dict) -> str:
    """The fingerprint of an upload: the sent file's own hash, with what was added over it once there is any."""
    plain = f"upload:{(video.source_mp4 or {}).get('sha256', '')}"
    if edits:
        plain += json.dumps(edits, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(plain.encode()).hexdigest()


def mp4_is_current(video: Video, title: Scene | None, scenes: list[Scene]) -> bool:
    """The MP4 still says what the video says now. A "Săn Sale" video has no scenes: its own fingerprint (the episode and
    the sound settings, `sansale.signature`) is what the render stored, so that is what it is compared with."""
    if video.kind in sansale.SANSALE_KINDS and video.sansale:
        from . import sansale_voice  # it reads this module for new_key, so it is imported here

        return video.rendered_signature == sansale.signature(
            video.sansale["episode"], video.kind, sansale_voice.sound_state(video)
        )
    return video.rendered_signature == render_signature(video, title, scenes)


def render_signature(video: Video, title: Scene | None, scenes: list[Scene]) -> str:
    """Fingerprint of what changes the MP4 (text, seconds, photo, order, music, volume, narration); captions and
    keywords are left out."""
    if video.mode == "upload":  # a finished MP4 sent in whole, with the texts and music added over it
        return upload_signature(video, upload_edits(video))
    every = ([title] if title else []) + scenes
    # A clip joins its scene's part only when there is one, so MP4s rendered before clips existed stay current.
    # So does a clip speed other than 1×, and a moved text box, so a box in the template's place keeps the fingerprint from before.
    parts = [
        [
            scene.text,
            scene.seconds,
            scene.image_key,
            *([scene.video_key, scene.video_start] if scene.video_key else []),
            *([["video_speed", scene.video_speed]] if scene.video_speed not in (None, 1) else []),
            *([["video_loop", True]] if scene.video_key and scene.video_loop else []),
            # The clip's own sound and its words join only when heard, so MP4s rendered before them stay current.
            *([["video_sound", scene.words or []]] if scene.video_key and scene.video_sound else []),
            *([["text_position", *position]] if (position := signed_position(video, scene)) else []),
            # The studio's effects join only when set, so MP4s rendered before they existed stay current.
            *([["transition", scene.transition]] if scene.transition else []),
            *([["color", scene.color]] if scene.color else []),
            # "Khung ảnh" joins only when chosen, so MP4s rendered before it existed stay current.
            *(
                [["image_fit", photo_fit(video, scene), scene.image_crop_offset]]
                if framable(video, scene) and (scene.image_fit or scene.image_crop_offset is not None)
                else []
            ),
            *(
                # A half-frame photo's own photo joins too; other layers have none, so their fingerprint stays.
                [
                    [
                        "layers",
                        [
                            layer_fields(layer) | _own_photo(layer) | inset_fields(video, scene, layer)
                            for layer in layers
                        ],
                    ]
                ]
                if (layers := drawn_layers(video, scene))
                else []
            ),
            *([["sounds", [sound_fields(sound) for sound in scene.sounds]]] if scene.sounds else []),
            *([["music_level", scene.music_level]] if scene.music_level else []),
            # PC Shopee's "Trên" joins only when chosen, so MP4s rendered before it existed stay current.
            *([["text_zone", scene.text_zone]] if scene.text_zone else []),
            # "Ẩn chữ sau X giây" joins only when set, so MP4s rendered before it existed stay current.
            *([["text_hold", hold]] if (hold := text_hold(video, scene)) is not None else []),
            # Blurred boxes on the clip join only when there are some, so earlier MP4s stay current.
            *([["video_blur", blurred]] if (blurred := blur_of(scene)) else []),
            # A card shown part by part joins only then, so earlier MP4s stay current.
            *([["reveal", scene.reveal]] if scene.reveal else []),
        ]
        for scene in every
    ]
    # Without music or narration the fingerprint keeps the format MP4s rendered before those existed were
    # stored with, so they are not flagged as outdated.
    # The song's start joins only when moved, so MP4s rendered before it existed stay current.
    music = [video.music_key, video.music_volume, *([["music_start", video.music_start]] if video.music_start else [])]
    data = [parts, music] if video.music_key else parts
    # Joins only for a backdrop video, so slide videos rendered before modes existed stay current.
    if is_backdrop(video):
        data = [data, ["mode", video.mode]]
    voices = [narration_signature(video, scene) for scene in every]
    if any(voices):
        data = [data, voices]
    look = look_signature(video)
    if look is not None:
        data = [data, look]
    # The channel logo joins only while it is laid on, so MP4s rendered before logos existed stay current.
    if (logo := brands.logo_signature(video)) is not None:
        data = [data, logo]
    return hashlib.sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()


# A "Tiêu đề động" (title_motion.py) pops its slots in from 0.1 s to 1.7 s and has settled by 2.4 s, so its first frame
# is nearly empty: the thumbnail and the Facebook cover show this second instead.
TITLE_POSTER_SECOND = 2.6


def title_poster_second(scene: Scene) -> float | None:
    """The second of the scene's motion title where every slot is in place; None for a scene that is not one (or
    whose clip is not the motion any more), which stands for itself at its first frame."""
    made = scene.motion
    if not (scene.is_title and made and made.get("title") and made.get("clip_key") == scene.video_key):
        return None
    return round(max(0.0, min(TITLE_POSTER_SECOND, (scene.seconds or 3.0) - 0.2)), 2)


def motion_cover_second(db: DbSession, video: Video) -> float | None:
    """Where a platform's cover is taken in the MP4 when the video's title is a motion title (`title_poster_second`);
    None for any other title, which keeps the platform's own pick (or the first frame)."""
    from . import sansale_render  # imported here: it imports this module

    if (second := sansale_render.cover_second(video)) is not None:
        return second
    title, _ = split_scenes(db, video)
    return title_poster_second(title) if title is not None else None


def scene_still(storage: DirectoryStorage, scene: Scene, poster: bool = False) -> Path | Image.Image | None:
    """What the scene's first frame is drawn from: the clip's frame at its start time, or the photo. With `poster`
    (the thumbnail) a motion title is drawn from its settled frame."""
    if scene.video_key:
        if not storage.exists(scene.video_key):
            return None
        try:
            second = title_poster_second(scene) if poster else None
            frame = frame_at(storage.path(scene.video_key), scene.video_start if second is None else second)
        except ClipError:
            return None
        if blurred := blur_of(scene):
            # Framed like the render, then blurred where the render blurs, so every preview shows the boxes.
            fitted = ImageOps.fit(frame.convert("RGB"), (FRAME_WIDTH, FRAME_HEIGHT), Image.Resampling.BICUBIC)
            return blur_image(fitted, tuple(tuple(box) for box in blurred))
        return frame
    if scene.image_key and storage.exists(scene.image_key):
        return storage.path(scene.image_key)
    return None


def refresh_thumbnail(db: DbSession, storage: DirectoryStorage, video: Video, title: Scene | None) -> None:
    """The thumbnail is the title scene's preview; it follows every change of that photo, clip or text."""
    if video.mode == "upload":
        return  # no scenes: its thumbnail is a frame of the file (upload_mp4.py)
    old = video.thumbnail_key
    still = scene_still(storage, title, poster=True) if title is not None else None
    if still is None:
        video.thumbnail_key = None
    else:
        key = new_key(video.id, "thumb", "jpg")
        storage.save_bytes(key, thumbnail_bytes(still, title.text, render_options(video), text_position(video, title)))
        video.thumbnail_key = key
    if old and old != video.thumbnail_key:
        storage.delete(old)


def scene_inputs(video: Video, title: Scene | None, scenes: list[Scene]) -> tuple[SceneInput | None, list[SceneInput]]:
    backdrop = is_backdrop(video)

    def to_input(scene: Scene) -> SceneInput:
        clip_seconds = scene.video_seconds - scene.video_start if scene.video_key and scene.video_seconds else None
        # Over a backdrop a content scene needs no picture of its own, and the backdrop clip loops, never ends.
        own_picture = backdrop and not scene.is_title
        return SceneInput(
            scene.id,
            scene.is_title,
            scene.text,
            scene.seconds,
            own_picture or bool(scene.image_key or scene.video_key),
            scene.voice_text if spoken(video, scene) else "",
            made_voice_seconds(video, scene),
            None if backdrop else clip_seconds,
            own_picture or bool(scene.keywords or scene.keywords_en),
            scene.video_speed,
            text_size(video, scene.is_title),
            text_case(video, scene.is_title),
            photo_credit(scene),
            bool(scene.video_key and scene.video_loop),
            blurry_photo(storage, video, scene),
            text_font(video),
            render_options(video).profile.text_width,
        )

    storage = get_storage()
    return (to_input(title) if title else None), [to_input(scene) for scene in scenes]


def group_qc(db: DbSession, video: Video) -> dict:
    """The "QC & duyệt" of the video's group, every field present (qc_config.py)."""
    topic = db.get(KnowledgeTopic, video.knowledge_topic_id) if video.knowledge_topic_id else None
    return qc_config.of(topic.qc_config if topic is not None else None)


def mp4_qc(db: DbSession, video: Video, config: dict | None = None) -> dict | None:
    """The render's QC with its length judged against the group's range now (qc.rejudge_length)."""
    low, high = qc_config.range_of(config or group_qc(db, video), "channel_seconds")
    return qc.rejudge_length(video.qc, video.mp4_seconds, low, high)


def run_checks(db: DbSession, video: Video, title: Scene | None, scenes: list[Scene]) -> Checks:
    title_input, scene_input = scene_inputs(video, title, scenes)
    # Of the pinned comment, only its survey line is checked for banned words: its title and its list are the title
    # scene and the scenes, which warn by themselves; a word there would otherwise warn twice (pinned.py).
    source = pinned.scenes_source(title, scenes, pinned.product_names(db, video.id), video.topic)
    posts = {"caption": video.caption, "pinned_comment": video.pinned_survey}
    config = group_qc(db, video)
    checks = check_script(
        title_input,
        scene_input,
        posts,
        knowledge.banned_words(db, video),
        qc_config.range_of(config, "total_seconds"),
        qc_config.range_of(config, "scene_count"),
    )
    checks.warnings.extend(pinned.validate(video.pinned_survey, source, video.extra_comments))
    for scene in scenes:
        # A photo layer without a photo of its own shows its scene's: a clip, or no picture, leaves it nothing.
        drawn = drawn_layers(video, scene)
        if any(layer.kind == "photo" and not layer_photo_key(layer) for layer in drawn):
            missing = (
                CARD_PHOTO_MISSING
                if any(is_card_layer(layer) and not layer.image_key for layer in drawn)
                else HALF_PHOTO_MISSING
                if any(is_half_layer(layer) for layer in drawn)
                else PHOTO_LAYER_MISSING
            )
            checks.blocking.append(Issue(missing, scene.id, "image"))
    checks.warnings.extend(tier_warnings(video, title, scenes))
    checks.warnings.extend(logo_warnings(video, scenes))
    checks.warnings.extend(inset_warnings(video, scenes))
    return checks


LOGO_ON_TEXT = "Logo đè lên chữ của cảnh: dời logo (thẻ “Logo”) hoặc dời chữ"


def logo_warnings(video: Video, scenes: list[Scene]) -> list[Issue]:
    """A yellow warning for each content scene whose text the channel logo covers, where both are really drawn (the
    render keeps each inside the layout profile's edges by itself, so only an overlap can be wrong)."""
    if brands.logo_signature(video) is None:
        return []
    options = render_options(video)
    x, y, size = logo_box(options.profile, options.logo_position, options.logo_size)
    warnings = []
    for scene in scenes:
        last = scene is scenes[-1]
        if captioned(options, False, last, spoken(video, scene)):
            continue  # "Cộng dồn" draws no text of the scene's own
        position = text_position(video, scene)
        rect = text_rect(scene.text, False, options, tuple(position) if position else None, last, scene.text_zone)
        if rect and rect[0] < x + size and x < rect[2] and rect[1] < y + size and y < rect[3]:
            warnings.append(Issue(LOGO_ON_TEXT, scene.id, "text"))
    return warnings


def drawn_text(video: Video, scene: Scene) -> str:
    """The text the render lays over the scene: its own, except in a "Săn Sale Build PC" video, whose scenes draw their words
    in the graphic (buildpc_scenes), so a second copy over it would only repeat them."""
    return "" if video.buildpc else scene.text


def tier_warnings(video: Video, title: Scene | None, scenes: list[Scene]) -> list[Issue]:
    """Yellow warnings for PC Shopee's compact text: a title line over 14 characters, a scene's main line over 16 or its
    sub line over 4 words. The text still renders, shrunk to fit; the warning says which line to shorten. A Build PC video
    draws no scene text, so it has none."""
    if video.buildpc:
        return []
    values = effective(video)
    warnings: list[Issue] = []
    try:
        if values["title_layout"] == "three_tier" and title is not None and title.text.strip():
            for line in title_problems(parse_title(parse_scene_text(title.text))):
                warnings.append(
                    Issue(f"Dòng tiêu đề “{line}” dài hơn {TITLE_MAX_CHARS} ký tự: chữ sẽ tự thu nhỏ", title.id, "text")
                )
        if values["scene_text_layout"] == "two_tier":
            for scene in scenes[:-1]:  # the call to action is in tiers too but, a fixed line, is never warned about
                if not scene.text.strip():
                    continue
                for line in scene_problems(parse_scene(parse_scene_text(scene.text))):
                    warnings.append(
                        Issue(
                            f"Chữ cảnh “{line}” quá dài (dòng chính tối đa {SCENE_MAX_CHARS} ký tự, dòng phụ {SCENE_MAX_SUB_WORDS} từ): "
                            "hãy rút gọn, ví dụ *LOGITECH G304* không dây",
                            scene.id,
                            "text",
                        )
                    )
    except MarkupError:
        pass  # a text with a broken mark is reported by the text's own check
    return warnings


def _last_failed(db: DbSession, video_id: int) -> Job | None:
    """The latest finished job when it failed; cancelled jobs leave the video as it was before them."""
    job = db.scalar(
        select(Job).where(Job.video_id == video_id, Job.status.in_(("done", "failed"))).order_by(Job.id.desc()).limit(1)
    )
    return job if job is not None and job.status == "failed" else None


def queue_position(db: DbSession, job: Job) -> int:
    return db.scalar(select(func.count()).select_from(Job).where(Job.status == "queued", Job.id <= job.id))


# A video with its MP4 and no job, by where its posts stand: "Xong" said nothing about posting (2026-11-12).
POST_STAGE_LABELS = {"ready": "Chờ đăng", "scheduled": "Đã hẹn giờ", "posted": "Đã đăng"}


def post_stage(extras: dict) -> str:
    """Out anywhere (`posted_on`), else a Facebook post set for later, else waiting to be posted."""
    if extras.get("posted_on"):
        return "posted"
    post = extras.get("post")
    return "scheduled" if post and post.get("state") == "scheduled" else "ready"


def _with_post_stage(status: dict, extras: dict) -> dict:
    """The status of a "done" video named by its posting, with `post_stage` (None while not done)."""
    if status["status"] != "done":
        return {**status, "post_stage": None}
    stage = post_stage(extras)
    return {**status, "status_label": POST_STAGE_LABELS[stage], "post_stage": stage}


def _status(db: DbSession, video: Video, job: Job | None, failed: Job | None) -> dict:
    if job is not None and job.status == "queued":
        code, label = "queued", f"Chờ thứ {queue_position(db, job)}"
    elif job is not None:
        code = {
            "render": "rendering",
            "sansale_render": "rendering",
            "publish": "publishing",
            "tiktok_publish": "publishing",
            "youtube_publish": "publishing",
            "unpublish": "unpublishing",
            "check": "checking",
            "image": "imaging",
            "image_edit": "editing",
            "image_marks": "editing",
            "photos": "finding",
            "voice": "voicing",
        }.get(job.kind, "writing")
        label = STATUS_LABELS[code]
    elif video.mp4_key:
        code, label = "done", STATUS_LABELS["done"]
    elif failed is not None:
        code, label = "failed", STATUS_LABELS["failed"]
    else:
        code, label = "draft", STATUS_LABELS["draft"]
    return {"status": code, "status_label": label}


def _job_payload(job: Job | None) -> dict | None:
    if job is None:
        return None
    return {
        "id": job.id,
        "kind": job.kind,
        # The one scene an image job makes a photo for; None for every other job.
        "scene_id": job.scene_id,
        "image_provider": job.image_provider,
        "status": job.status,
        # A render or motion job waiting for a render machine ("ready") or being rendered on one ("taken").
        "node_stage": job.node_stage,
        "error": job.error,
        "error_detail": job.error_detail,
        "created_by": job.created_by.name if job.created_by else None,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
    }


def publications_of(db: DbSession, video_id: int) -> list[Publication]:
    """Every post of the video, newest first, cancelled and deleted ones included."""
    return list(
        db.scalars(
            select(Publication)
            .where(Publication.video_id == video_id, Publication.platform == "facebook")
            .order_by(Publication.id.desc())
        )
    )


def publication_of(db: DbSession, video_id: int) -> Publication | None:
    """The newest post still on its way or on the platform."""
    return next((post for post in publications_of(db, video_id) if post.status in OPEN_POST_STATUSES), None)


def pending_publication(db: DbSession, video_id: int) -> Publication | None:
    """The post the publish job works on; at most one, by the partial unique index."""
    return next((post for post in publications_of(db, video_id) if post.status == "pending"), None)


def tiktok_posts_of(db: DbSession, video_id: int) -> list[Publication]:
    """The video's TikTok posts, made by hand in TikTok's app or sent through TikTok's API, newest first."""
    return list(
        db.scalars(
            select(Publication)
            .where(
                Publication.video_id == video_id,
                Publication.platform == "tiktok",
                # A post waiting for its link ("Bài đăng"'s "Tải MP4") is not out yet.
                Publication.status != "pending_link",
            )
            .order_by(Publication.id.desc())
        )
    )


# Platforms whose post may also be recorded by hand with its link (routes_manual_posts.py); the app also sends to them
# through their API (YouTube private upload, Instagram through its Page).
MANUAL_PLATFORMS = {"youtube": "YouTube Shorts", "instagram": "Instagram Reels"}


# Every platform a video's MP4 may be posted to, in the order the app lists them.
POST_PLATFORMS = ("facebook", "tiktok", "youtube", "instagram")


def manual_posts_of(db: DbSession, video_id: int) -> list[Publication]:
    """The video's posts on YouTube Shorts and Instagram Reels, newest first: recorded by hand, uploaded private to
    YouTube through the member's own connection (routes_youtube.py), or posted to Instagram through its Page
    (routes_instagram.py). A post that never reached the platform and was replaced or cancelled is left out."""
    return list(
        db.scalars(
            select(Publication)
            .where(
                Publication.video_id == video_id,
                Publication.platform.in_(MANUAL_PLATFORMS),
                Publication.status.not_in(("pending_link", "cancelled")),
            )
            .order_by(Publication.id.desc())
        )
    )


def manual_post_payload(post: Publication) -> dict:
    return {
        "id": post.id,
        "platform": post.platform,
        "platform_label": MANUAL_PLATFORMS[post.platform],
        "url": post.post_url,
        "at": live_at(post).isoformat(),
        "created_by": post.created_by.name,
        "created_by_id": post.created_by_id,
        # pending (uploading to YouTube) | private (uploaded, waiting to be made public in YouTube Studio) | published
        # | deleted; one recorded by hand is published.
        "status": post.status,
        "channel": post.channel.name if post.channel else None,
        # "app_api": sent by the app (YouTube upload, Instagram through its Page), "manual_link": recorded by hand.
        "source": post.source,
        # An Instagram post through the API: its Page, and its time while it waits for it ("Hủy hẹn").
        "fanpage": post.fanpage.name if post.fanpage else None,
        "scheduled_at": post.scheduled_at.isoformat() if post.status == "scheduled" and post.scheduled_at else None,
        # A private upload: when its member planned to make it public (a reminder), and where to do it.
        "planned_at": post.scheduled_at.isoformat() if post.status == "private" and post.scheduled_at else None,
        # When it was found gone from the platform, and when the worker last looked (the periodic check).
        "closed_at": post.closed_at.isoformat() if post.closed_at else None,
        "checked_at": post.checked_at.isoformat() if post.checked_at else None,
        "studio_url": (
            f"https://studio.youtube.com/video/{post.external_id}/edit"
            if post.platform == "youtube" and post.external_id and post.source == "app_api"
            else None
        ),
    }


def tiktok_post_payload(post: Publication) -> dict:
    return {
        "id": post.id,
        "url": post.post_url,
        "account": post.affiliate_account.name if post.affiliate_account else None,
        # For "Gửi lại" to send the draft to the same account.
        "account_id": post.affiliate_account_id,
        "at": live_at(post).isoformat(),
        "created_by": post.created_by.name,
        "created_by_id": post.created_by_id,
        # pending | published | cancelled; one recorded by hand is published.
        "status": post.status,
        # "draft" | "direct" for a post sent through TikTok's API, None for one posted by hand.
        "mode": post.publish_mode,
        "privacy_level": post.privacy_level,
    }


def _video_link(db: DbSession, video: Video | None) -> dict | None:
    if video is None:
        return None
    title, _ = split_scenes(db, video)
    return {"id": video.id, "title": video_name(video, title), "platform": video.platform}


def published_publication(db: DbSession, video_id: int) -> Publication | None:
    return next((post for post in publications_of(db, video_id) if is_published(post)), None)


def is_published(post: Publication) -> bool:
    # Facebook publishes a scheduled reel by itself, so nothing here changes when the time comes.
    return post.status == "published" or (
        post.status == "scheduled" and post.scheduled_at is not None and post.scheduled_at <= now()
    )


def live_at(post: Publication) -> datetime:
    # The publish job stamps published_at when the upload ends, which for a scheduled reel is before it goes live.
    # A post cancelled before its upload has neither.
    return post.scheduled_at or post.published_at or post.created_at


REFERENCE_MODE_LABELS = {
    "quick": "Nhanh",
    "twostep": "Hai bước tự động",
    "review": "Duyệt phân tích trước",
    "reuse": "Dùng mẫu đã học",
    "footage": "Edit từ footage",
}


def reference_frames(sample: VideoReference) -> list[dict]:
    return [
        {"second": frame["second"], "note": frame.get("note", ""), "url": f"/api/references/{sample.id}/frames/{n}.jpg"}
        for n, frame in enumerate(sample.frames, start=1)
    ]


def reference_payload(db: DbSession, video: Video) -> dict | None:
    """The sample video a video is learned from ("Từ video mẫu"), for its card on the video page."""
    if not video.reference_mode:
        return None
    sample = db.get(VideoReference, video.reference_id) if video.reference_id else None
    analyzed = bool(sample and sample.analysis.strip())
    return {
        "id": sample.id if sample else None,
        "created_by_id": sample.created_by_id if sample else None,  # only they delete it
        "mode": video.reference_mode,
        "mode_label": REFERENCE_MODE_LABELS.get(video.reference_mode, video.reference_mode),
        "source_name": sample.source_name if sample else None,
        "source_url": sample.source_url if sample else None,
        "seconds": sample.seconds if sample else None,
        "transcript": sample.transcript if sample else "",
        "analysis": sample.analysis if sample else "",
        "frames": reference_frames(sample) if sample else [],
        # The way "review": the analysis is written and waits for a member before the script.
        "awaiting_review": video.reference_mode == "review" and analyzed and not video.has_script,
    }


def thumbnail_url(video: Video) -> str | None:
    """The title-scene frame of the last render, versioned so a new render is not served from the cache."""
    return f"/api/videos/{video.id}/thumbnail.jpg?v={_version(video.thumbnail_key)}" if video.thumbnail_key else None


def publication_payload(post: Publication | None, by_page: dict[int | None, analytics.Median]) -> dict | None:
    """`by_page`: analytics.medians, read once per request."""
    if post is None:
        return None
    published = is_published(post)
    return {
        "id": post.id,
        "status": "published" if published else post.status,
        "fanpage": post.fanpage.name if post.fanpage else None,
        "scheduled_at": post.scheduled_at.isoformat() if post.scheduled_at else None,
        "at": live_at(post).isoformat(),
        "url": facebook.reel_url(post.remote_id) if published and post.remote_id else None,
        "created_by": post.created_by.name,
        "created_by_id": post.created_by_id,
        "fanpage_owner_id": post.fanpage.owner_id if post.fanpage else None,
        "closed_at": post.closed_at.isoformat() if post.closed_at else None,
        "closed_by": post.closed_by.name if post.closed_by else None,
        "checked_at": post.checked_at.isoformat() if post.checked_at else None,
        "metrics": metrics.payload(post, by_page),
        "comment": post_comments.payload(post),
    }


def posted_fanpage_ids(video: Video, posts: list[Publication]) -> list[int]:
    """The Pages that hold the current MP4, so the same file is not posted to them again."""
    return [
        post.fanpage_id
        for post in posts
        if post.status in LIVE_POST_STATUSES and post.remote_mp4_key == video.mp4_key and post.fanpage_id is not None
    ]


def _version(*parts: object) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[:12]


def motion_payload(scene: Scene) -> dict | None:
    """A scene's motion while its clip is the one the motion made, or while that clip is being made; else None
    (another photo or clip took its place, or its job failed)."""
    motion = scene.motion
    if not motion or not (motion.get("pending") or (motion.get("clip_key") and motion["clip_key"] == scene.video_key)):
        return None
    return {"html": motion["html"], "seconds": motion["seconds"], "pending": bool(motion.get("pending"))}


def title_motion_payload(scene: Scene) -> dict | None:
    """The title scene's "Tiêu đề động" (title_motion.py): its layout, how many dishes, whether the scene shows it
    (`mode`) and whether its clip is made (`ready`) or being made (`pending`); None for a scene without one."""
    made = scene.motion
    if not scene.is_title or not made or not made.get("title"):
        return None
    shown = bool(made.get("clip_key") and made["clip_key"] == scene.video_key)
    return {
        "layout": made["title"]["layout"],
        "requested": made["title"].get("requested", "auto"),
        "count": made["title"]["count"],
        "mode": "motion" if shown or made.get("pending") else "classic",
        "ready": bool(made.get("clip_key")) and not made.get("pending"),
        "pending": bool(made.get("pending")),
        "has_classic": bool(made.get("classic")),
        "labels": made["title"].get("labels", []),
        "reveal_times": made["title"].get("reveal_times"),
        # Per slot: its own photo's address (None while it follows its scene's photo) and the scene it was told to
        # take from (None: the scene in the same place below the title).
        "slots": [
            {
                "photo_url": (
                    f"/api/title-motion/{scene.id}/slots/{index}/photo?v={_version(slot['image_key'])}"
                    if slot.get("image_key")
                    else None
                ),
                "from_scene": slot.get("from_scene"),
            }
            for index, slot in enumerate(
                [*(made["title"].get("slots") or []), *([{}] * made["title"]["count"])][: made["title"]["count"]]
            )
        ],
    }


def photo_credit(scene: Scene) -> dict | None:
    """The credit the scene's shown photo asks for, without its url; None for no photo, a clip, or a photo that needs
    none. Kept only while the photo it was noted for is still the scene's (any other photo ends it)."""
    credit = scene.image_credit
    if not (scene.image_key and not scene.video_key and isinstance(credit, dict)):
        return None
    if credit.get("url") != scene.image_source:
        return None
    return {name: value for name, value in credit.items() if name != "url"}


def text_area(options: RenderOptions, scene: Scene, tier_mode: bool) -> dict:
    """The edges the scene's text keeps to (reels_render.layout), the clear margin of its picture that may leave them
    (the compact text's), and `home`: where it goes when nobody placed it, null for the top."""
    profile = options.profile
    low = tier_mode and not scene.is_title and scene.text_zone == "bottom"
    return {
        "left": profile.text_left,
        "top": profile.text_top_min,
        "right": profile.text_right,
        "bottom": profile.subtitle_bottom,
        "inset": PAD if tier_mode else 0,
        "home": list(SCENE_CENTRE_LOW) if low else None,
    }


def scene_payload(
    video: Video,
    scene: Scene,
    checks: Checks,
    reserve: int | None = None,
    last: bool = False,
    title: Scene | None = None,
) -> dict:
    image = f"/api/scenes/{scene.id}"
    size, case = text_size(video, scene.is_title), text_case(video, scene.is_title)
    voice_seconds = made_voice_seconds(video, scene)
    style = preview_look(video, scene.is_title)
    # PC Shopee's tiers and "Cộng dồn" change what the preview draws, so they join its address (only when in use, so the
    # addresses of every other video stay as they were).
    options = render_options(video)
    tier_mode = tiered(options, scene.is_title, last)
    caption_mode = captioned(options, scene.is_title, last, spoken(video, scene))
    if tier_mode or caption_mode:
        style = [
            *style,
            "pc",
            tier_mode,
            caption_mode,
            last,
            scene.text_zone,
            options.pc_style,
            options.pc_title_style,
            spoken(video, scene) if caption_mode else "",
        ]
    position = text_position(video, scene)
    if position:
        style = [*style, "text_position", *position]
    # A framed photo's preview also follows its fit, its square, the logo's row and its text's height.
    frame_look = (
        ["fit", photo_fit(video, scene), scene.image_crop_offset, scene.text, reserve] if framable(video, scene) else []
    )
    style = [*style, *frame_look]
    # Over a backdrop a scene with an inset photo is previewed as the render lays it: the title's picture under it.
    preview_look_extra = []
    insets = [layer for layer in scene.layers if is_half_layer(layer)]
    if title is not None and is_backdrop(video) and insets:
        preview_look_extra = [
            "inset",
            title.video_key or title.image_key,
            title.video_start,
            *[[layer_fields(layer), inset_fields(video, scene, layer), layer_photo_key(layer)] for layer in insets],
        ]
    still = scene.video_key or scene.image_key
    previewed = [*style, *preview_look_extra]
    return {
        "id": scene.id,
        "video_id": scene.video_id,
        "is_title": scene.is_title,
        "text": scene.text,
        "seconds": scene.seconds,
        "seconds_auto": scene.seconds_auto,
        "keywords": scene.keywords,
        "keywords_en": scene.keywords_en,
        "image_prompt": scene.image_prompt,
        "voice_text": scene.voice_text,
        "spoken_text": spoken(video, scene),
        # Known once a render has made the narration for the current text; None until then.
        "voice_seconds": voice_seconds,
        "voice_url": f"{image}/voice.mp3?v={_version(scene.voice_key)}" if voice_seconds is not None else None,
        # An MP3 a member uploaded reads instead of the voice service ("Giọng tải lên"), with its file's name.
        "voice_custom": is_custom_voice(scene),
        "voice_name": scene.voice_name if is_custom_voice(scene) else None,
        "fitted_seconds": fit_seconds(scene.seconds, voice_seconds),
        "has_image": bool(scene.image_key),
        # An AI photo: the card offers "Tạo lại ảnh AI" instead of "Tạo ảnh AI".
        "image_ai": bool(scene.image_key) and (scene.image_source or "").startswith("ai:"),
        # Changed by "Sửa ảnh" since the photo came in: the card offers "Khôi phục ảnh gốc".
        "image_edited": bool(scene.image_key and scene.image_original_key),
        # "Tìm chữ/logo tự động": the boxes found on the photo now shown ([] when none); None until looked for.
        "image_marks": marks_of(scene),
        # Picked by "Tự tìm ảnh" and not yet changed by a member: the card says "Tự chọn, kiểm tra lại".
        "image_auto": bool(scene.image_key) and scene.image_auto,
        # A stock photo whose licence asks for credit (Wikimedia CC BY...): the line to put in the post; None if not.
        "image_credit": photo_credit(scene),
        "image_error": scene.image_error,
        "image_url": f"{image}/image?v={_version(scene.image_key)}" if scene.image_key else None,
        "video": {
            "url": f"{image}/video?v={_version(scene.video_key)}",
            # "Làm mờ vùng": boxes blurred for the whole scene, fractions of the 1080x1920 frame.
            "blur": blur_of(scene),
            "seconds": scene.video_seconds,
            "start": scene.video_start,
            "speed": scene.video_speed,
            "loop": scene.video_loop,
            # "Tiếng gốc": the clip's own sound is heard in the render; `words` say whether captions follow it.
            "sound": scene.video_sound,
            "words": len(scene.words or []),
        }
        if scene.video_key
        else None,
        "preview_url": (
            f"{image}/preview.jpg?v={_version(scene.video_key, scene.video_start, blur_of(scene), scene.text, *previewed)}"
            if scene.video_key
            else f"{image}/preview.jpg?v={_version(scene.image_key, scene.text, *previewed)}"
            if scene.image_key
            else None
        ),
        # "Cộng dồn": the steps the studio's player lays over the scene's picture (routes_videos.scene_cumulative), and the
        # preview without the sample phrase drawn into it; None for every scene that shows no such captions.
        "cumulative_url": (
            f"{image}/cumulative?v={_version(*style, scene.voice_seconds, len(scene.voice_words or []))}"
            if caption_mode
            else None
        ),
        "live_preview_url": (
            f"{image}/preview.jpg?live=true&v={_version(scene.video_key or scene.image_key, scene.text, *style)}"
            if caption_mode and (scene.video_key or scene.image_key)
            else None
        ),
        # Where a member dragged this scene's box; None: the video's place (content scenes) or the template's.
        "text_position": [scene.text_x, scene.text_y] if scene.text_x is not None else None,
        "placed_at": position,  # where it goes after all: its own place, the video's, or None (the template's)
        # The drag is drawn from the frame without text and the exact box image the renderer overlays.
        "frame_url": (
            f"{image}/frame.jpg?v={_version(still, scene.video_start, blur_of(scene), *frame_look)}" if still else None
        ),
        # "Khung ảnh": how the photo fills the frame; None for a title, a clip or a backdrop video's scene.
        "image_frame": frame_payload(video, scene, reserve),
        "textbox_url": (
            f"{image}/textbox.png?v={_version(scene.text, *preview_look(video, scene.is_title), *(['pc', last, options.pc_style, options.pc_title_style] if tier_mode else []))}"
            if scene.text.strip()
            and not caption_mode
            and (
                tier_mode
                or text_problem(scene.text, scene.is_title, size, case, options.text_font, options.profile.text_width)
                is None
            )
            else None
        ),
        "text_problem": None
        if tier_mode
        else text_problem(scene.text, scene.is_title, size, case, options.text_font, options.profile.text_width),
        # Where its text may be dragged (text_area), for the page's windows and preview.
        "text_area": text_area(options, scene, tier_mode),
        "transition": scene.transition,
        "color": scene.color,
        "layers": [layer_payload(layer, text_case(video, False), video) for layer in scene.layers],
        "sounds": [sound_payload(sound) for sound in scene.sounds],
        "music_level": scene.music_level,
        "text_zone": scene.text_zone,
        "text_hold_sec": scene.text_hold_sec,  # its own "Ẩn chữ sau X giây"; None: the video's
        "voice_id": scene.voice_id,  # its own voice; None: the video's
        # A "Cảnh động" (motion.py): its markup and seconds while the scene shows its clip or it is being made.
        "motion": motion_payload(scene),
        "title_motion": title_motion_payload(scene),
        "blocking": [issue.message for issue in checks.blocking if issue.scene_id == scene.id],
        "warnings": [issue.message for issue in checks.warnings if issue.scene_id == scene.id],
        # The same, each with the field it is about, so the page can offer the fix beside it ("Lặp clip"), and a
        # banned word's own text, so the page lists a field's banned words on one line.
        "issues": [
            {"message": issue.message, "field": issue.field, "level": level}
            | ({"word": issue.word} if issue.word else {})
            for level, found in (("blocking", checks.blocking), ("warning", checks.warnings))
            for issue in found
            if issue.scene_id == scene.id
        ],
    }


REVIEW_LABELS = {"pending_review": "Chờ duyệt", "approved": "Đã duyệt", "rejected": "Đã bỏ"}


def _review_fields(video: Video) -> dict:
    """The review gate on a list row: a video with no MP4 has nothing to review yet, and with the gate off
    (`REVIEW_GATE`) the row carries no label, so the web neither blocks nor lists it."""
    from . import review  # review.py reads this module's checks, so it cannot be imported at the top

    return {
        "review_status": video.review_status,
        "review_label": REVIEW_LABELS.get(video.review_status, "") if video.mp4_key and review.gate_enabled() else "",
    }


def _upload_payload(db: DbSession, video: Video) -> dict | None:
    if video.mode != "upload" or not video.source_mp4:
        return None
    source = video.source_mp4
    sender = db.get(User, source.get("uploaded_by")) if source.get("uploaded_by") else None
    return {
        "size_bytes": source.get("size_bytes"),
        "sha256": source.get("sha256"),
        "uploaded_at": source.get("uploaded_at"),
        "uploaded_by": sender.name if sender else None,
        "via": video.written_via,
        "app": video.assistant_app,
        "note": video.upload_note,
        "texts": source.get("texts", []),
        # The sent file, which the page plays under the texts it previews.
        "source_url": f"/api/videos/{video.id}/source.mp4?v={_version(source.get('storage_key'))}",
    }


def _labels(video: Video, title: Scene | None, scenes: list[Scene], job: Job | None, failed: Job | None) -> dict:
    return {
        # "Giữ media" and the day the worker deletes this video's media files (None when it was, or will not be).
        "keep_media": video.keep_media,
        "media_cleaned_at": video.media_cleaned_at.isoformat() if video.media_cleaned_at else None,
        "mp4_outdated": bool(video.mp4_key) and not mp4_is_current(video, title, scenes),
        # A failed re-render keeps the old MP4 and the "Xong" status, with this extra label.
        "rerender_failed": job is None
        and bool(video.mp4_key)
        and failed is not None
        and failed.kind in ("render", "sansale_render"),
    }


def assistant_writer(app: str) -> str:
    """Who wrote a script through MCP, named by the assistant (ChatGPT, Claude, Muse...) when it is known."""
    return f"{app or 'Trợ lý AI'} của thành viên qua kết nối MCP (gói đăng ký, không tốn phí AI của nhóm)"


def made_via(video: Video) -> str:
    """How the video's script came: "assistant" (a member's own Claude through MCP), "sample" ("Từ video mẫu"),
    "clone" ("Nhân bản", a TikTok version included), "manual" ("Tự viết") or "ai" (the team's AI service)."""
    if video.written_via == "assistant":
        return "assistant"
    if video.reference_id is not None or video.reference_mode:
        return "sample"
    if video.clone_source:
        return "clone"
    if video.hand_written:
        return "manual"
    return "ai"


def content_types(db: DbSession) -> list[str]:
    """The "Loại nội dung" the team's videos use: one per type whatever its case (the first spelling met wins), in
    Vietnamese order. Members pick from them, and the AI that writes a script is told them."""
    seen: dict[str, str] = {}
    for kind in db.scalars(select(Video.content_type).where(Video.content_type != "").order_by(Video.id)):
        seen.setdefault(kind.casefold(), kind)
    return sorted(seen.values(), key=lambda kind: unicodedata.normalize("NFD", kind).casefold())


def _script_job(db: DbSession, video: Video) -> Job | None:
    """The last finished job that wrote the video's script; None for one written by hand or by an assistant."""
    return db.scalar(
        select(Job)
        .where(Job.video_id == video.id, Job.kind.in_(("script", "clone", "learn")), Job.status == "done")
        .order_by(Job.id.desc())
        .limit(1)
    )


def script_writer(db: DbSession, video: Video) -> str | None:
    """Who wrote the video's script, so reviewers know what they read: a member's own Claude through MCP, or the
    provider and model of the job that wrote it."""
    if video.written_via == "assistant":
        return assistant_writer(video.assistant_app)
    job = _script_job(db, video)
    return llm.label(job.llm_provider, job.llm_model) if job else None


def script_at(db: DbSession, video: Video) -> str | None:
    """When the script was written, for the progress line: its last job's end, or the video's making when no job
    wrote it (by hand, or sent by an assistant over MCP)."""
    if not video.has_script:
        return None
    job = _script_job(db, video) if video.written_via != "assistant" else None
    return (job.finished_at if job and job.finished_at else video.created_at).isoformat()


def title_of(video: Video, title: Scene | None) -> str:
    if video.kind in sansale.SANSALE_KINDS:  # no title scene: the title is the one typed for the post
        return plain_title((video.sansale or {}).get("post_title") or "")
    if title is None and video.mode == "upload":  # a finished MP4 has no title scene: its name is the title
        return plain_title(video.name or "")
    return plain_title(title.text) if title is not None and title.text.strip() else ""


def video_name(video: Video, title: Scene | None) -> str:
    """How lists name a video: its own name ("… (bản 2)"), else its title scene's text, else its topic."""
    return video.name or title_of(video, title) or video.topic


# What "Nhân bản" and "Nhân bản xáo cảnh" add to a name: "(copy)" (older copies), "(bản N)", "(xáo N)", "(biến thể N: …)".
NAME_SUFFIX = re.compile(r"(\s*\((?:copy|bản \d+|xáo \d+|biến thể \d+[^)]*)\))+\s*$", re.IGNORECASE)


def base_name(name: str | None) -> str:
    """The name without the copy suffixes at its end, so a copy of a copy carries one suffix, not a pile."""
    return NAME_SUFFIX.sub("", name or "").strip()


def _plain_title(text: str | None) -> str:
    return " ".join((text or "").replace("*", "").split()).casefold()


def title_review(video: Video, title: Scene | None) -> bool:
    """A "Nhân bản xáo cảnh" copy (shuffle.py) whose title scene still says what its source's did: the app asks for a
    new title until it changes or a member presses "Bỏ qua"."""
    return video.review_title is not None and _plain_title(title_of(video, title)) == _plain_title(video.review_title)


def shuffle_payload(db: DbSession, video: Video, title: Scene | None) -> dict | None:
    """The video page's banner on a "Nhân bản xáo cảnh" copy: its source, whether a new title is still asked for, and
    the other copies (or the source) whose title is the same as this one's."""
    if video.scene_order is None:
        return None
    source = db.get(Video, video.shuffled_from_id) if video.shuffled_from_id else None
    mine = _plain_title(title_of(video, title))
    same = []
    if source is not None and mine:
        rows = db.execute(
            select(Video, Scene)
            .join(Scene, (Scene.video_id == Video.id) & Scene.is_title.is_(True))
            .where(or_(Video.shuffled_from_id == source.id, Video.id == source.id), Video.id != video.id)
            .order_by(Video.id)
        ).all()
        same = [
            {"id": other.id, "name": video_name(other, other_title)}
            for other, other_title in rows
            if _plain_title(title_of(other, other_title)) == mine
        ]
    return {
        "source": {"id": source.id, "name": video_name(source, split_scenes(db, source)[0])} if source else None,
        "review": title_review(video, title),
        "same_title": same,
    }


def notes_payload(db: DbSession, video: Video, title: Scene | None, scenes: list[Scene]) -> list[dict]:
    """The studio's notes in the order of the video, each with the scene playing at its second now."""
    every = ([title] if title else []) + scenes
    ends, end = [], 0.0
    for scene in every:
        end += fit_seconds(scene.seconds, made_voice_seconds(video, scene))
        ends.append(end)
    rows = db.execute(
        select(VideoNote, User.name)
        .join(User, User.id == VideoNote.created_by_id)
        .where(VideoNote.video_id == video.id)
        .order_by(VideoNote.at, VideoNote.id)
    ).all()
    payload = []
    for note, author in rows:
        index = next((number for number, value in enumerate(ends) if note.at < value), len(every) - 1)
        payload.append(
            {
                "id": note.id,
                "at": note.at,
                "scene_id": every[index].id if every else None,
                "text": note.text,
                "status": note.status,
                "reply": note.reply,
                "created_by": author,
                "created_by_id": note.created_by_id,  # only they delete it
                "created_at": note.created_at.isoformat(),
            }
        )
    return payload


def _media_due_at(db: DbSession, video: Video) -> str | None:
    due = media_cleanup.soon(db, now(), video_id=video.id)
    return due[0].due_at.isoformat() if due else None


def layout_payload(video: Video) -> dict:
    """The video's layout profile as the page draws it, and its logo where the render lays it."""
    options = render_options(video)
    profile = options.profile
    x, y, size = logo_box(profile, options.logo_position, options.logo_size)
    return {
        "profile": options.layout_profile,
        "text_top_min": profile.text_top_min,
        "text_left": profile.text_left,
        "text_right": profile.text_right,
        "subtitle_bottom": profile.subtitle_bottom,
        "logo_top_min": LOGO_TOP_MIN,
        "logo": {
            "x": x,
            "y": y,
            "size": size,
            "own": options.logo_position is not None or options.logo_size is not None,
        },
    }


def buildpc_state(video: Video) -> dict | None:
    """What the page shows of a "Săn Sale Build PC" video (buildpc_jobs.py keeps the state in `videos.buildpc["build"]`):
    whether its scenes are being made, how many are left, and the reason one stopped the chain; None for any other video."""
    if video.mode != EPISODE_MODE or not video.buildpc:
        return None
    from .buildpc_scenes import NEEDS_PHOTO

    build = video.buildpc.get("build")
    error = build.get("error") if build else None
    return {
        # The scenes that show the product's photo; the others are graphics with no picture to find.
        "photo_scene_ids": [s["scene_id"] for s in video.buildpc.get("scenes") or [] if s["id"] in NEEDS_PHOTO],
        "episode": video.buildpc.get("episode"),
        "part": video.buildpc.get("part"),
        "building": build is not None and not error,
        "left": len(build.get("todo") or []) if build else 0,
        "error": error,
    }


def sansale_state(video: Video, has_affiliate: bool, has_photo: bool = True) -> dict | None:
    """What the page shows of a "Săn Sale" video: its episode, the problems with it (named, each with the input to fix)
    and whether the data changed since the last render; None for a video made of scenes."""
    if video.kind not in sansale.SANSALE_KINDS or not video.sansale:
        return None
    # They read this module for new_key, so are imported here.
    from . import sansale_issues, sansale_photos, sansale_voice

    episode = video.sansale["episode"]
    rendered = video.sansale.get("rendered")
    post_title = video.sansale.get("post_title") or ""
    sound = sansale_voice.sound_state(video)
    voice = sansale_voice.page_state(video, episode)
    reading = voice["on"]
    session = object_session(video)
    compat = buildpc_compat.warnings_for_video(session, video.id) if session and video.kind == "sansale-buildpc" else []
    state = {
        "episode": episode,
        "photos": {
            media_id: sansale_photos.public(video.id, media_id, item)
            for media_id, item in (video.sansale.get("photos") or {}).items()
        },
        # With a voice the length is the audio's (the scenes last as long as it); the page says when some line is not made yet.
        "seconds": voice["seconds"] if reading else sansale.seconds(episode),
        "post_title": post_title,
        "outdated": sansale.is_outdated(episode, video.kind, rendered, sound),
        "rendered": rendered is not None,
        "voice": voice,
        "problems": [{"id": f"compat_{r['code']}", "field": "compat", "message": r["message"]} for r in compat]
        + sansale.problems(
            episode,
            video.kind,
            now=datetime.now(UTC),
            rendered=rendered,
            post_title=post_title,
            has_affiliate=has_affiliate,
            has_photo=has_photo,
            length=voice["seconds"] if reading else None,
            intro_seconds=round(
                sum(
                    item["frames"]
                    for item in sansale_voice.timeline(episode, sansale_voice.spoken_seconds(video, episode))["intro"]
                )
                / sansale_voice.FPS,
                1,
            ),
            product_seconds=(sansale_voice.spoken_seconds(video, episode) or {}).get("product"),
            sound=sound,
            voice={
                "missing": len(sansale_voice.lines_to_make(video, episode)) if reading else 0,
                "fallback": [line["label"] for line in sansale_voice.used_fallback(video, episode)] if reading else [],
            },
        ),
    }
    state["scenes"] = sansale_issues.scenes(video, episode)
    state["issues"] = sansale_issues.issues(video, episode, state["problems"])
    return state


def _has_product_photo(video: Video, products: list) -> bool:
    """Whether a Săn Sale video has a picture for its product: its own, one it names or one an attached product keeps."""
    episode = (video.sansale or {}).get("episode") or {}
    return bool(episode.get("photo") or episode.get("photo_media") or any(p.image_key for p in products))


def video_payload(db: DbSession, video: Video) -> dict:
    from . import review  # review.py reads this module's checks, so it cannot be imported at the top

    title, scenes = split_scenes(db, video)
    job = active_job(db, video.id)
    failed = _last_failed(db, video.id)
    checks = run_checks(db, video, title, scenes) if video.has_script else Checks()
    # Every framed photo starts on one line below the tallest text box of the video's framed scenes.
    reserve = text_reserve(get_storage(), video, scenes)
    topic = knowledge.topic_of(db, video)
    posts = publications_of(db, video.id)
    # One small query, and only for a video that has posts: this payload answers every save and poll of the editor.
    by_page = analytics.medians(db) if posts else {}
    extras = list_extras(db, [video])[video.id]
    products = affiliate.products_of(db, video.id) if video.kind in sansale.SANSALE_KINDS else []
    pinned_source = pinned.scenes_source(title, scenes, pinned.product_names(db, video.id), video.topic)
    payload = {
        "id": video.id,
        "topic": video.topic,
        "title": title_of(video, title),
        "name": video.name,
        "title_review": title_review(video, title),
        "has_script": video.has_script,
        "hand_written": video.hand_written,
        "buildpc": buildpc_state(video),
        "kind": video.kind,
        "sansale": sansale_state(
            video, bool(products) or bool(sansale.buy_link_of(video)), _has_product_photo(video, products)
        )
        if video.kind in sansale.SANSALE_KINDS
        else None,
        # Where a "Tự viết" script came from (the imported file's name, a source video's link); "" when unsaid.
        "source_note": video.source_note,
        "title_options": video.title_options,
        "caption": video.caption,
        "hashtags": video.hashtags,
        # What a post sends: the caption, then the hashtags it does not already hold.
        "post_text": hashtags.post_text(video.caption, video.hashtags),
        # The caption for TikTok: the caption text without its Facebook hashtags, then the group's TikTok set.
        "tiktok_caption": hashtags.tiktok_caption(video.caption, topic.name if topic else None),
        "affiliates": video.affiliates,
        "platform": video.platform,
        "variant_of": _video_link(db, db.get(Video, video.variant_of_id)) if video.variant_of_id else None,
        "variants": [
            _video_link(db, variant)
            for variant in db.scalars(select(Video).where(Video.variant_of_id == video.id).order_by(Video.id))
        ],
        # A "Nhân bản xáo cảnh" copy's banner; None for any other video.
        "shuffle": shuffle_payload(db, video, title),
        "tiktok_posts": [tiktok_post_payload(post) for post in tiktok_posts_of(db, video.id)],
        # YouTube Shorts and Instagram Reels, posted by hand from the same MP4.
        "manual_posts": [manual_post_payload(post) for post in manual_posts_of(db, video.id)],
        # A YouTube claim noted by hand (youtube_claims.py): the YouTube row shows "Bị chặn" while one is active.
        "youtube_claim": youtube_claims.payload(db, video.id),
        "suggest": {
            "state": "pending" if video.suggest_requested_at else ("failed" if video.suggest_error else "idle"),
            "error": video.suggest_error,
            "at": video.suggested_at.isoformat() if video.suggested_at else None,
        },
        # The products whose links go in the comment under the video's reels (post_comments.py).
        "affiliate_product_ids": [product.id for product in affiliate.products_of(db, video.id)],
        # "Dòng khảo sát", the part a member types, and the whole comment as it reads now: "Copy ghim" and the
        # Page's comment use the latter (pinned.py).
        "pinned_survey": video.pinned_survey,
        "pinned_comment_text": pinned.render(video.pinned_survey, pinned_source),
        "extra_comments": video.extra_comments,
        "self_review": video.self_review,
        "music_suggestions": video.music_suggestions,
        "created_by": video.created_by.name,
        # Only its maker deletes it, or its scenes (ownership.py).
        "created_by_id": video.created_by_id,
        "created_at": video.created_at.isoformat(),
        **_with_post_stage(_status(db, video, job, failed), extras),
        **_labels(video, title, scenes, job, failed),
        # The day its media files will be deleted, shown only in the last days before.
        "media_due_at": _media_due_at(db, video),
        "locked": job is not None,
        # "Không dùng tiêu đề" and whether the group asks for a title at all (qc_config.title_required).
        "no_title": video.no_title,
        "title_required": group_qc(db, video)["title_required"],
        "queue": extras.get("queue"),
        "suggested_post_at": extras.get("suggested_post_at"),
        "active_job": _job_payload(job),
        "failed_job": _job_payload(failed) if job is None else None,
        "mp4": {
            "url": f"/api/videos/{video.id}/video.mp4?v={_version(video.mp4_key)}",
            "download_url": f"/api/videos/{video.id}/video.mp4?download=1&v={_version(video.mp4_key)}",
            "seconds": video.mp4_seconds,
            "render_seconds": video.render_seconds,
            "rendered_at": video.rendered_at.isoformat() if video.rendered_at else None,
            # Automatic QC of this MP4 (qc.py); None for an MP4 rendered before QC existed.
            "qc": mp4_qc(db, video),
        }
        if video.mp4_key
        else None,
        "thumbnail_url": thumbnail_url(video),
        **brands.payload_of(db, video),
        # Where text, captions and the logo go (reels_render.layout), for the page's drag windows and preview.
        "layout": layout_payload(video),
        "music": {
            "url": f"/api/videos/{video.id}/music.mp3?v={_version(video.music_key)}",
            "name": video.music_name,
        }
        if video.music_key
        else None,
        "music_volume": video.music_volume,
        "music_start": video.music_start,
        "ai_effects": video.ai_effects,
        # The "Mẫu dựng" it wears ({id, name, source: video|group|member}), None for none.
        "edit_template": (
            {name: video.edit_template.get(name) for name in ("id", "name", "source")}
            if isinstance(video.edit_template, dict)
            else None
        ),
        "notes": notes_payload(db, video, title, scenes),
        "voice_enabled": video.voice_enabled,
        "mode": video.mode,
        # "MP4 tải lên" (upload_mp4.py): what ffprobe read, who sent the file and when, and their note.
        "media_info": video.media_info,
        "upload": _upload_payload(db, video),
        "made_via": made_via(video),
        "assistant_app": video.assistant_app,
        "content_type": video.content_type,
        "options": effective(video),
        **_review_fields(video),
        # "Chiến lược & Kịch bản theo nhịp" (strategy.py): None for a video made without them.
        "strategy": video.strategy,
        "beats": video.beats,
        "review": review.payload(db, video, checks if video.has_script else None) if video.mp4_key else None,
        "publication": publication_payload(publication_of(db, video.id), by_page),
        "publications": [publication_payload(post, by_page) for post in posts],
        "posted_fanpage_ids": posted_fanpage_ids(video, posts),
        # Where it is out, as on the list: the page's row of platform icons.
        "posted_on": extras["posted_on"],
        "posted_links": extras["posted_links"],
        "posted_states": extras["posted_states"],
        "fanpages": [
            {
                "id": page.id,
                "name": page.name,
                "owner": page.owner.name if page.owner else None,
                # Whose it is: the page lists the viewer's own Pages first (brief part B2).
                "owner_id": page.owner_id,
                # The group it posts: the publish dialog starts on the viewer's own Page of the video's group (B3).
                "knowledge_topic_id": page.knowledge_topic_id,
                # The TikTok account picked for the Page on /fanpages: its videos' Đăng TikTok card opens with it.
                "tiktok_account_id": page.tiktok_account_id,
                # The YouTube channel picked for the Page: its videos' "Tải lên YouTube" opens with it.
                "youtube_channel_id": page.youtube_channel_id,
                # The Instagram account linked to the Page, where "Đăng bài" › Instagram posts; None when none.
                "instagram_username": (page.instagram_username or page.instagram_user_id)
                if page.instagram_user_id
                else None,
                "error": page.check_error,
            }
            for page in fanpages.in_use(db)
        ],
        "knowledge_topic": topic.name if topic else None,
        "knowledge_topic_id": video.knowledge_topic_id,
        # Who made the group: its maker may send a teammate's video back to a group of the video's maker.
        "knowledge_topic_owner_id": topic.created_by_id if topic else None,
        # "Không dùng cảnh có người" of its group: assistants pick footage by it (MCP).
        "no_people": bool(topic and topic.no_people),
        "plan_idea": _plan_idea(db, video),
        "script_by": script_writer(db, video) if video.has_script else None,
        # When the script was written, for the progress line under the title.
        "script_at": script_at(db, video),
        "clone_of": {
            "title": video.clone_source["title"],
            "request": video.clone_source["request"],
        }
        if video.clone_source
        else None,
        "reference": reference_payload(db, video),
        # "Clone" from "Phân tích đối thủ": the competitor's video it was built from, and its sample comments.
        "competitor_source": competitors.source_payload(db, video),
        "title_scene": scene_payload(video, title, checks) if title else None,
        "scenes": [
            scene_payload(video, scene, checks, reserve, last=scene is scenes[-1], title=title) for scene in scenes
        ],
        "video_blocking": [issue.message for issue in checks.blocking if issue.scene_id is None],
        "video_warnings": [
            {"field": issue.field, "message": issue.message} for issue in checks.warnings if issue.scene_id is None
        ],
        "can_render": video.has_script and not checks.blocking and job is None,
    }
    return payload


def _plan_idea(db: DbSession, video: Video) -> dict | None:
    """The 30-day plan idea the video was made from, to compare against while editing, and when the plan means the
    video to go out ("Đăng" starts with that time)."""
    idea = db.scalar(select(TopicPlanItem).where(TopicPlanItem.video_id == video.id))
    if idea is None:
        return None
    post_at = plans.suggested_post_at(db.get(KnowledgeTopic, idea.knowledge_topic_id), idea)
    return {
        "id": idea.id,
        "knowledge_topic_id": idea.knowledge_topic_id,
        "day": idea.day,
        "topic": idea.topic,
        "pain_group": idea.pain_group,
        "pain": idea.pain,
        "hook": idea.hook,
        "suggested_post_at": post_at.isoformat() if post_at else None,
    }


def made_from(db: DbSession) -> tuple[set[int], set[int]]:
    """The videos that have a TikTok version, and those a Facebook clone was made from ("Nhân bản", a version for
    another Page), for the list's suggestions on "Bài đăng"; read once per list."""
    tiktok = set(db.scalars(select(Video.variant_of_id).where(Video.variant_of_id.is_not(None))))
    sources = db.scalars(
        select(Video.clone_source["video_id"].as_integer()).where(
            Video.clone_source.is_not(None), Video.platform == "facebook"
        )
    )
    return tiktok, {source for source in sources if source is not None}


def list_extras(db: DbSession, videos: list[Video]) -> dict[int, dict]:
    """What a video's card on /videos shows besides itself, by video id: its topic group, its 30-day plan day, and
    its Facebook posts: whether one is out or set for later, its views and how its best post did at 48 hours.
    Everything is read in a few queries for the whole list, and the Page medians once."""
    ids = [video.id for video in videos]
    if not ids:
        return {}
    queued = {
        item.video_id: {"id": item.id, "fanpage": page, "error": item.error}
        for item, page in db.execute(
            select(PageQueueItem, Fanpage.name).join(Fanpage).where(PageQueueItem.video_id.in_(ids))
        )
    }
    topics = {topic.id: topic for topic in db.scalars(select(KnowledgeTopic))}
    groups = {topic.id: topic.name for topic in topics.values()}
    ideas = list(db.scalars(select(TopicPlanItem).where(TopicPlanItem.video_id.in_(ids))))
    days = {idea.video_id: idea.day for idea in ideas}
    suggested = {}
    for idea in ideas:
        topic = topics.get(idea.knowledge_topic_id)
        at = plans.suggested_post_at(topic, idea) if topic else None
        suggested[idea.video_id] = at.isoformat() if at else None
    posts = db.execute(
        select(Publication, Fanpage.name)
        .outerjoin(Fanpage, Fanpage.id == Publication.fanpage_id)
        .where(
            Publication.video_id.in_(ids),
            Publication.platform == "facebook",
            Publication.status.in_(LIVE_POST_STATUSES),
        )
    ).all()
    readings: dict[tuple[int, str], PostMetrics] = {}
    if posts:
        for row in db.scalars(select(PostMetrics).where(PostMetrics.publication_id.in_([p.id for p, _ in posts]))):
            readings[(row.publication_id, row.window)] = row
    by_page = analytics.medians(db) if posts else {}
    on_tiktok = set(
        db.scalars(
            select(Publication.video_id).where(
                Publication.video_id.in_(ids), Publication.platform == "tiktok", Publication.status != "pending_link"
            )
        )
    )
    products = dict(
        db.execute(
            select(VideoAffiliateProduct.video_id, func.count())
            .where(VideoAffiliateProduct.video_id.in_(ids))
            .group_by(VideoAffiliateProduct.video_id)
        ).all()
    )
    # Where each video is out: Facebook from its live posts, the others from any post recorded or sent there.
    elsewhere: dict[int, set[str]] = {}
    # The link of each platform's newest post, for the icon to open it.
    links: dict[int, dict[str, str]] = {}
    # A TikTok post the video is on only as a draft in its owner's inbox: out for the worker, not yet public.
    tiktok_modes: dict[int, set[str | None]] = {}
    for video_id, platform, url, mode in db.execute(
        select(Publication.video_id, Publication.platform, Publication.post_url, Publication.publish_mode)
        .where(
            Publication.video_id.in_(ids),
            Publication.platform != "facebook",
            Publication.status.in_(LIVE_POST_STATUSES),
            # An Instagram post set for later is not out until the worker posts it at its time.
            ~((Publication.platform == "instagram") & (Publication.status == "scheduled")),
        )
        .order_by(Publication.id)
    ):
        elsewhere.setdefault(video_id, set()).add(platform)
        if platform == "tiktok":
            tiktok_modes.setdefault(video_id, set()).add(mode)
        if url:
            links.setdefault(video_id, {})[platform] = url
    by_video: dict[int, list[tuple[Publication, str]]] = {}
    for post, page in posts:
        by_video.setdefault(post.video_id, []).append((post, page or ""))
    extras = {}
    for video in videos:
        live = [(post, page) for post, page in by_video.get(video.id, []) if is_published(post)]
        later = sorted(
            ((post, page) for post, page in by_video.get(video.id, []) if not is_published(post)),
            key=lambda item: item[0].scheduled_at or item[0].created_at,
        )
        extras[video.id] = {
            "knowledge_topic": groups.get(video.knowledge_topic_id),
            "plan_day": days.get(video.id),
            "suggested_post_at": suggested.get(video.id),
            "queue": queued.get(video.id),
            "post": _post_summary(live, later, readings, by_page),
            # A TikTok post of this video (its TikTok version's or its own MP4's): the card says "Đã đăng" for it.
            "tiktok_posted": video.id in on_tiktok,
            # The products attached to it (their links go in the pinned comment): the list marks a product video.
            "product_count": products.get(video.id, 0),
            # Every platform the video is out on, in a fixed order, for the card's "Đã đăng" line.
            "posted_on": [
                platform
                for platform in POST_PLATFORMS
                if (platform == "facebook" and live) or platform in elsewhere.get(video.id, set())
            ],
            "posted_links": _posted_links(live, links.get(video.id, {})),
            # What a platform's icon must not hide: "draft" while the only TikTok posts are inbox drafts.
            "posted_states": {"tiktok": "draft"} if tiktok_modes.get(video.id) == {"draft"} else {},
        }
    return extras


def _posted_links(live: list[tuple[Publication, str]], others: dict[str, str]) -> dict[str, str]:
    """Where to open each platform's post: the newest live Facebook reel, and the recorded link of the others."""
    links = dict(others)
    reels = [post for post, _ in live if post.remote_id]
    if reels:
        newest = max(reels, key=lambda post: post.published_at or post.created_at)
        links["facebook"] = facebook.reel_url(newest.remote_id)
    return {platform: links[platform] for platform in POST_PLATFORMS if platform in links}


def _post_summary(
    live: list[tuple[Publication, str]],
    later: list[tuple[Publication, str]],
    readings: dict[tuple[int, str], PostMetrics],
    by_page: dict,
) -> dict | None:
    """The card's post line. Views are each live post's `latest` reading added up; the 48-hour line is of the post
    with the most views, and only its `48h` reading, so posts are compared at the same age."""
    if not live and not later:
        return None
    if not live:
        post, page = later[0]
        return {
            "state": "scheduled",
            "fanpage": page,
            "fanpages": sorted({name for _, name in later if name}),
            "pages": len(later),
            "at": live_at(post).isoformat(),
            "views": None,
            "views_48h": None,
            "shares": None,
            "share_rate": None,
            "share_met": None,
            "times_median": None,
            "is_winner": False,
        }

    def latest_views(item: tuple[Publication, str]) -> int:
        row = readings.get((item[0].id, "latest"))
        return row.views if row is not None and row.views is not None else -1

    counted = [latest_views(item) for item in live if latest_views(item) >= 0]
    post, page = max(live, key=latest_views)
    mark = readings.get((post.id, "48h"))
    views_48h, shares_48h = (mark.views, mark.shares) if mark is not None else (None, None)
    analysis = analytics.of_post(post, views_48h, shares_48h, by_page)
    return {
        "state": "posted",
        "fanpage": page,
        # Every Page it is out on or set for, for the list's Fanpage filter.
        "fanpages": sorted({name for _, name in [*live, *later] if name}),
        "pages": len(live),
        "at": live_at(post).isoformat(),
        "views": sum(counted) if counted else None,
        "views_48h": views_48h,
        "shares": shares_48h,
        "share_rate": analysis["share_rate"],
        "share_met": analysis["share_rate"] >= analytics.SHARE_GOAL if analysis["share_rate"] is not None else None,
        "times_median": analysis["times_median"],
        "is_winner": analysis["is_winner"],
    }


def list_payload(
    db: DbSession, video: Video, family: tuple[set[int], set[int]] = (set(), set()), extras: dict | None = None
) -> dict:
    """`family`: made_from, and `extras`: this video's list_extras, both read once per list."""
    extras = extras or {
        "knowledge_topic": None,
        "plan_day": None,
        "suggested_post_at": None,
        "queue": None,
        "post": None,
        "tiktok_posted": False,
        "posted_on": [],
        "posted_links": {},
        "posted_states": {},
        "product_count": 0,
    }
    title, scenes = split_scenes(db, video)
    job = active_job(db, video.id)
    failed = _last_failed(db, video.id)
    return {
        "id": video.id,
        "topic": video.topic,
        "title": title_of(video, title),
        "name": video.name,
        "platform": video.platform,
        # The video a TikTok version was made from: the list shows the version on its source's card.
        "variant_of_id": video.variant_of_id,
        "has_tiktok_version": video.id in family[0],
        "cloned": video.id in family[1],
        "created_by": video.created_by.name,
        # Whose it is: the list starts on the viewer's own ("Của tôi").
        "created_by_id": video.created_by_id,
        "created_at": video.created_at.isoformat(),
        # Its kind on the list: how the script came, how it is built, its products and its "Loại nội dung".
        "made_via": made_via(video),
        "assistant_app": video.assistant_app,
        "mode": video.mode,
        "content_type": video.content_type,
        # A "Nhân bản xáo cảnh" copy still showing its source's title: the card says to change it.
        "title_review": title_review(video, title),
        **_labels(video, title, scenes, job, failed),
        **_review_fields(video),
        "thumbnail_url": thumbnail_url(video),
        **extras,
        **_with_post_stage(_status(db, video, job, failed), extras),
    }
