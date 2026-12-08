"""The MCP tool that writes the voice of a "Săn Sale" episode (docs/decisions/2026-12-07-sansale-voice-music.md): whether it is
read, what each scene says (and, when asked, the caption shown for it), the voice and its speed. It goes through the page's own
saves (`routes_sansale.patch_episode`, `routes_videos.patch_video`), so the checks, the draft rule and the "chưa render lại"
fingerprint are the same. It makes no audio unless `generate` is true, which queues the job the page's “Tạo giọng đọc” queues."""

from typing import Annotated

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DbSession

from . import sansale, sansale_intro, sansale_voice
from .errors import ApiError
from .models import Session, Video
from .routes_sansale import SansalePatch, make_voice, patch_episode
from .routes_videos import VideoPatchBody, patch_video
from .storage import DirectoryStorage


class Line(BaseModel):
    key: Annotated[
        str,
        Field(
            pattern=r"^(intro1|intro2|intro3|intro|hook|product|price|f1|f2|f3|fit|verdict|outro)$",
            description="Cảnh: intro1/intro2/intro3 (Intro dài) hoặc intro (Intro ngắn), chỉ tập 1 Build PC; hook, product (sản phẩm), price (giá), f1/f2/f3 (Tính năng 1–3), fit (Hợp với ai), verdict (Đánh giá, chỉ Review), outro (tiến độ/kết)",
        ),
    ]
    voice: str | None = Field(
        None,
        max_length=sansale.VOICE_LINE_MAX,
        description='Lời ĐỌC của cảnh, viết số và tên tiếng Anh theo cách đọc ("hai củ chín", "đê đê rê bốn", "vi giê a"); chuỗi rỗng để đọc đúng phụ đề',
    )
    caption: str | None = Field(
        None,
        max_length=160,
        description='Phụ đề hiện trên màn, viết chuẩn ("2,9 triệu", "DDR4"); bỏ trống thì giữ nguyên',
    )


def _captions(episode: dict, lines: list[Line]) -> dict:
    """The episode's own fields that carry the captions given, with the rest of each list kept."""
    patch: dict = {}
    captions = list(episode["captions"])
    features = [dict(item) for item in episode.get("features") or []]
    fit = None
    intro: dict = {}
    for line in lines:
        if line.caption is None:
            continue
        if line.key in ("hook", "product", "price", "outro"):
            captions[("hook", "product", "price", "outro").index(line.key)] = line.caption
            patch["captions"] = captions
        elif line.key in sansale_intro.ALL_KEYS:
            intro[line.key] = line.caption
        elif line.key == "fit":
            fit = {"caption": line.caption}
        else:
            number = int(line.key[1]) - 1
            if number >= len(features):
                raise ApiError(
                    422, "invalid_sansale", f"Chưa có Tính năng {number + 1}: thêm cảnh trước khi viết phụ đề"
                )
            features[number]["caption"] = line.caption
            patch["features"] = features
    if fit is not None:
        patch["fit"] = fit
    if intro:
        patch["intro"] = {"captions": intro}
    return patch


def ensure_first_episode(video: Video) -> None:
    if video.kind != "sansale-buildpc" or video.sansale["episode"].get("tap") != 1:
        raise ApiError(409, "intro_only_episode_1", "Intro chỉ có ở tập 1 của video Săn Sale Build PC")


def save(
    db: DbSession,
    me: Session,
    storage: DirectoryStorage,
    video_id: int,
    enabled: bool | None,
    lines: list[Line] | None,
    voice_id: str | None,
    voice_speed: float | None,
    generate: bool,
    shop: str | None = None,
    say_shop: bool | None = None,
) -> dict:
    video = db.get(Video, video_id)
    if video is None:
        raise ApiError(404, "video_not_found", "Không tìm thấy video")
    if video.kind not in sansale.SANSALE_KINDS or not video.sansale:
        raise ApiError(409, "not_sansale", "Video này không phải kiểu “Săn Sale”")
    nothing = enabled is None and lines is None and voice_id is None and voice_speed is None and not generate
    if nothing and shop is None and say_shop is None:
        raise ApiError(
            422, "invalid", "Truyền ít nhất một trong enabled, lines, voice_id, voice_speed, generate, shop, say_shop"
        )
    if (shop is not None or say_shop is not None) and video.kind != "sansale-review":
        raise ApiError(409, "not_review", "Chỉ video Review mới có tên shop trong lời đọc")
    if any(line.key in sansale_intro.ALL_KEYS for line in lines or []):
        ensure_first_episode(video)
    options = {}
    if voice_id is not None:
        options["voice_id"] = voice_id
    if voice_speed is not None:
        options["voice_speed"] = voice_speed
    if options:
        patch_video(video_id, VideoPatchBody(options=options), me, db, storage)
    episode: dict = {}
    if shop is not None:
        episode["shop"] = shop
    if say_shop is not None:
        episode["say_shop"] = say_shop
    if lines:
        episode |= _captions(video.sansale["episode"], lines)
    voice: dict = {}
    if enabled is not None:
        voice["on"] = enabled
    if lines:
        voice["lines"] = {line.key: (line.voice or "") for line in lines if line.voice is not None}
    if voice:
        episode["voice"] = voice
    if episode:
        patch_episode(video_id, SansalePatch(episode=episode), me, db)
    if generate:
        make_voice(video_id, me, db)
    db.refresh(video)
    stored = video.sansale["episode"]
    state = sansale_voice.page_state(video, stored)
    # The tool names a feature's line by its number.
    numbers = {sansale_voice.feature_key(stored, n): f"f{n + 1}" for n in range(len(stored.get("features") or []))}
    return {
        "id": video_id,
        "shop": stored.get("shop", ""),
        "say_shop": bool(stored.get("say_shop")),
        "voice": {
            "on": state["on"],
            "voice_id": state["voice_id"],
            "speed": state["speed"],
            "lines": [
                {
                    "key": numbers.get(line["key"], line["key"]),
                    "caption": line["caption"],
                    "voice": line["typed"] or line["caption"],
                    "made_seconds": line["made"]["seconds"] if line["made"] else None,
                    "fallback": bool(line["made"] and line["made"]["fallback"]),
                }
                for line in state["lines"]
            ],
        },
        "seconds": state["seconds"],
        "seconds_is_real": state["complete"],
        "cost": state["cost"],
        "note": (
            "Chưa tạo giọng: bấm “Tạo giọng đọc” trên trang video (hoặc generate = true) để nghe thử; render cũng tự tạo "
            "những câu còn thiếu. Giọng đã tạo của câu không đổi được dùng lại, không tốn thêm."
        ),
    }
