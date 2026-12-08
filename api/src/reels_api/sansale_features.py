"""The MCP tool that writes the "Tính năng" and "Hợp với ai" scenes of a Build PC episode
(docs/decisions/2026-12-06-sansale-features.md). It goes through the page's own save (`routes_sansale.patch_episode`), so
the checks, the draft rule and the "chưa render lại" fingerprint are the same; the models below only give the tool its
schema, with the limits in the descriptions, so an assistant is refused by field before it reaches them."""

from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DbSession

from . import product_images, sansale, sansale_intro, sansale_photos
from .errors import ApiError
from .models import AffiliateProduct, Session, Video
from .routes_sansale import SansalePatch, patch_episode
from .sansale_voice_tool import ensure_first_episode
from .storage import DirectoryStorage


class Focus(BaseModel):
    """A box on the picture, each number a fraction of its width or height."""

    x: float = Field(ge=0, le=1, description="Cạnh trái của vùng, 0 là mép trái ảnh, 1 là mép phải")
    y: float = Field(ge=0, le=1, description="Cạnh trên của vùng, 0 là mép trên ảnh, 1 là mép dưới")
    w: float = Field(gt=0, le=1, description="Bề rộng vùng; vùng hẹp (0,25) thì zoom mạnh (tối đa 3 lần)")
    h: float = Field(gt=0, le=1, description="Chiều cao vùng")


class Feature(BaseModel):
    label: str = Field(
        min_length=1,
        max_length=sansale.FEATURE_LABEL_MAX,
        description="Chữ lớn trên màn, tối đa 16 ký tự (tự viết hoa)",
    )
    sub: str = Field("", max_length=40, description="Dòng phụ nhỏ, tối đa 4 từ, có thể để trống")
    caption: str = Field(
        "",
        max_length=160,
        description="Phụ đề (và lời đọc sau này) của cảnh, tối đa 20 từ; trống thì cảnh không có phụ đề; trên 12 từ thì cảnh dài 4,0 giây thay vì 3,2",
    )
    focus: Focus | None = Field(None, description="Vùng nhấn trên ảnh sản phẩm (không dùng cho tập mới)")
    icon: Literal["wifi", "ram", "vrm", "m2", "pcie", "fan", "size", "power", "none"] = Field(
        "none", description="Biểu tượng cạnh chữ lớn (không dùng cho tập mới)"
    )
    source: str = Field(
        "",
        max_length=sansale.FEATURE_SOURCE_MAX,
        description="Nguồn ảnh/clip: tự chụp, shop hoặc hãng (để người duyệt kiểm tra)",
    )
    star: bool = Field(False, description="Tính năng ăn tiền (tối đa 2): cảnh dài 4,0 giây, chữ lớn hơn")
    id: str | None = Field(
        None, description="Mã của tính năng (đọc ở sansale.episode.features[].id), để giọng và ảnh đi theo nó"
    )
    photo_url: str | None = Field(
        None,
        max_length=2000,
        description='Link ảnh riêng của cảnh: app tải về ngay. "" xoá ảnh; bỏ trống giữ ảnh đang có',
    )


class Point(BaseModel):
    """A spot on a scene's picture, each number a fraction of its width or height."""

    x: float = Field(ge=0, le=1, description="0 là mép trái ảnh, 1 là mép phải")
    y: float = Field(ge=0, le=1, description="0 là mép trên ảnh, 1 là mép dưới")


Scene = Literal["product", "f1", "f2", "f3"]


class Fit(BaseModel):
    tags: list[Annotated[str, Field(max_length=sansale.FEATURE_LABEL_MAX)]] | None = Field(
        None,
        max_length=sansale.FIT_TAGS_MAX,
        description='1–3 chip, mỗi chip tối đa 16 ký tự (ví dụ "BUILD PC MỚI"); danh sách rỗng bỏ cả cảnh "Hợp với ai"',
    )
    note: str | None = Field(None, max_length=40, description="Dòng lưu ý nhỏ, tối đa 40 ký tự")
    caption: str | None = Field(None, max_length=160, description="Phụ đề của cảnh, tối đa 20 từ, có thể để trống")


class Intro(BaseModel):
    on: bool | None = Field(None, description="Bật/tắt intro")
    variant: Literal["long", "short"] | None = Field(
        None, description="long: khoảng 10 giây, 3 nhịp; short: 3–5 giây, 1 nhịp"
    )
    header: str | None = Field(
        None, max_length=sansale_intro.HEADER_MAX, description="Dòng chữ nhỏ trên cùng, tối đa 28 ký tự"
    )


def save(
    db: DbSession,
    me: Session,
    video_id: int,
    features: list[Feature] | None,
    fit: Fit | None,
    feature_style: str | None,
    storage: DirectoryStorage,
    episode_photo_url: str | None = None,
    points: dict[Scene, Point | None] | None = None,
    intro: Intro | None = None,
) -> dict:
    """Writes what was given (a list of features replaces the whole list; `fit` changes only the fields sent; `[]` and an
    empty `tags` take the scenes away) and answers with what is stored and what is still wrong. `points` changes only the
    scenes it names (None takes a point away), after the features and pictures of the same call."""
    nothing = features is None and fit is None and feature_style is None and intro is None
    if nothing and episode_photo_url is None and not points:
        raise ApiError(
            422, "invalid", "Truyền ít nhất một trong features, fit, feature_style, episode_photo_url, points, intro"
        )
    video = db.get(Video, video_id)
    if video is None:
        raise ApiError(404, "video_not_found", "Không tìm thấy video")
    if video.kind not in sansale.SANSALE_KINDS:
        raise ApiError(409, "not_sansale", "Chỉ video Săn Sale mới có cảnh tính năng")
    if video.kind == "sansale-review" and fit is not None:
        raise ApiError(
            409,
            "review_fit",
            "Video Review không có cảnh “Hợp với ai” riêng: ô “Hợp với” nằm trong Đánh giá nhanh, sửa trên trang video",
        )
    if intro is not None:
        ensure_first_episode(video)
    episode: dict = {}

    def photo(url: str) -> int:
        media_id = sansale_photos.add_link(db, storage, video, me.user_id, url.strip())["media_id"]
        db.commit()
        return media_id

    if features is not None:
        before = video.sansale["episode"].get("features") or []
        items = [item.model_dump(exclude={"photo_url"}) for item in features]
        items = sansale.identified(
            [{k: v for k, v in item.items() if v is not None or k != "id"} for item in items], before
        )
        old = {item.get("id"): item for item in before}
        for item, given in zip(items, features, strict=True):
            # The list replaces the old one; a feature that stays keeps its picture and search words.
            kept = old.get(item["id"]) or {}
            item |= {k: kept[k] for k in ("photo_media", "photo_query", "point") if k in kept}
            if given.photo_url is not None:
                item.pop("photo_media", None)
                if given.photo_url.strip():
                    item["photo_media"] = photo(given.photo_url)
        episode["features"] = items
    if episode_photo_url is not None:
        episode["photo_media"] = photo(episode_photo_url) if episode_photo_url.strip() else None
    if fit is not None:
        episode["fit"] = fit.model_dump(exclude_none=True)
    if feature_style is not None:
        episode["variants"] = {"features": feature_style}
    if intro is not None:
        episode["intro"] = intro.model_dump(exclude_none=True)
    saved = None
    if episode:
        saved = patch_episode(video_id, SansalePatch(episode=episode), me, db)["sansale"]
    if points:
        saved = patch_episode(video_id, SansalePatch(episode=_pointed(video, points)), me, db)["sansale"]
    stored = saved["episode"]
    return {
        "id": video_id,
        "features": stored.get("features", []),
        "photo_media": stored.get("photo_media"),
        "point": stored.get("point"),
        "photos": saved["photos"],
        "fit": stored.get("fit"),
        "intro": stored.get("intro"),
        "feature_style": stored["variants"].get("features", "zoom"),
        "extra_seconds": round(sansale.extra_frames(stored) / 30, 1),
        "outdated": saved["outdated"],
        "problems": saved["problems"],
        "note": 'Chưa render: bấm Render ở trang video sau khi sửa. Đọc đủ tập bằng "Đọc video" (sansale.episode).',
    }


def _pointed(video: Video, points: dict) -> dict:
    """The change that puts the points on the stored scenes; a scene with no picture is refused, so a point never
    silently goes nowhere."""
    stored = video.sansale["episode"]
    features = [dict(item) for item in stored.get("features") or []]
    change: dict = {}
    for scene, point in points.items():
        value = None if point is None else point.model_dump()
        if scene == "product":
            if value and stored.get("photo_media") is None and stored.get("photo") is None:
                raise ApiError(422, "no_picture", "Cảnh Sản phẩm chưa có ảnh để đặt điểm chỉ")
            change["point"] = value
            continue
        index = int(scene[1:]) - 1
        if index >= len(features):
            raise ApiError(422, "no_scene", f"Tập không có tính năng {index + 1}")
        if value and features[index].get("photo_media") is None:
            raise ApiError(422, "no_picture", f"Tính năng {index + 1} chưa có ảnh riêng để đặt điểm chỉ")
        features[index]["point"] = value
        change["features"] = features
    return change


def picture_of(db: DbSession, storage: DirectoryStorage, video_id: int, scene: str) -> tuple[Path, dict | None]:
    """The file of the picture a scene shows and the point stored on it, for "Xem ảnh của cảnh Săn Sale"."""
    video = db.get(Video, video_id)
    if video is None or video.kind not in sansale.SANSALE_KINDS:
        raise ApiError(404, "video_not_found", "Không tìm thấy video Săn Sale")
    episode = video.sansale["episode"]
    if scene == "product":
        item, media = episode, episode.get("photo_media")
    else:
        features = episode.get("features") or []
        index = int(scene[1:]) - 1
        if index >= len(features):
            raise ApiError(422, "no_scene", f"Tập không có tính năng {index + 1}")
        item, media = features[index], features[index].get("photo_media")
    found = sansale_photos.of(video.sansale).get(str(media)) or {}
    if found.get("kind") == "video":
        raise ApiError(422, "clip_scene", "Cảnh này dùng clip, không có ảnh để xem")
    key = found.get("file")
    if key is None and scene == "product" and episode.get("photo") is not None:
        product = db.get(AffiliateProduct, episode["photo"])
        if product and product.image_key:
            key = product_images.key_of(product.image_key, product_images.LARGE)
    if key is None or not storage.exists(key):
        raise ApiError(404, "no_picture", "Cảnh này chưa có ảnh")
    return storage.path(key), item.get("point")
