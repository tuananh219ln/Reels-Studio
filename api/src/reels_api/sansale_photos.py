"""The pictures a member adds to a "Săn Sale" episode ("Dán", a link, "Chọn từ máy";
docs/decisions/2026-12-07-sansale-scene-photos.md).

Each is fetched or received at once, kept in the video's own folder and listed in `videos.sansale["photos"]` by a number;
the episode names it with `photo_media` (the main picture) or `features[i].photo_media`. A copy also goes to "Kho tư
liệu" under the product's name, so it is found again for another video. The product's own picture in the stock is never
changed."""

import hashlib
import io
import secrets
import tempfile
import urllib.parse
from pathlib import Path

from PIL import Image, ImageOps
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from . import clips, remote_media
from .errors import ApiError
from .models import AffiliateProduct, MediaItem, Video, VideoAffiliateProduct
from .storage import DirectoryStorage
from .uploads import UploadRejected, image_extension
from .videos import new_key

MAX_BYTES = 10 * 1024 * 1024
MIN_SIDE, SHARP_SIDE = 400, 800
MAX_PHOTOS = 40  # a video's pictures, the replaced ones included
STOCK_SITES = ("shutterstock.com", "gettyimages.", "istockphoto.com", "stock.adobe.com")
NOT_A_PICTURE = "Link không phải ảnh hoặc không tải được. Thử chuột phải › Sao chép hình ảnh rồi Dán."
SMALL = "Ảnh nhỏ, có thể mờ khi zoom"
WATERMARK = "Ảnh có thể có watermark"
_TYPES = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp", "mp4": "video/mp4"}
CLIP_MIN_SECONDS, CLIP_MAX_SECONDS = (
    2.0,
    4.0,
)  # a feature scene plays a short clip, cut to this length (docs/decisions/2026-12-09-feature-clips.md)


def invalid(message: str) -> ApiError:
    return ApiError(422, "invalid_photo", message)


def of(sansale: dict | None) -> dict:
    return (sansale or {}).get("photos") or {}


def media_type(key: str) -> str:
    return _TYPES.get(key.rsplit(".", 1)[-1], "application/octet-stream")


def public(video_id: int, media_id: str, item: dict) -> dict:
    """What the page and the assistants see of a picture."""
    return {
        "media_id": int(media_id),
        "url": f"/api/sansale/{video_id}/photos/{media_id}",
        "width": item["width"],
        "height": item["height"],
        "transparent": item["transparent"],
        "kind": item.get("kind", "image"),
        "seconds": item.get("seconds"),
        "source_url": item["source_url"],
        "warnings": item["warnings"],
    }


def ensure_known(sansale: dict, episode: dict) -> None:
    """Every picture the episode names is one of this video's."""
    named = [episode.get("photo_media"), *(item.get("photo_media") for item in episode.get("features") or [])]
    if any(media is not None and str(media) not in of(sansale) for media in named):
        raise invalid("Ảnh đã chọn không còn trong video này, hãy dán lại")
    if (main := of(sansale).get(str(episode.get("photo_media")))) and main.get("kind") == "video":
        raise invalid("Cảnh Sản phẩm chỉ nhận ảnh; clip dùng cho cảnh Tính năng")


def _checked(data: bytes) -> tuple[str, int, int, bool]:
    """(extension, width, height, whether some of it is see-through)."""
    if len(data) > MAX_BYTES:
        raise invalid("Ảnh quá 10 MB, hãy chọn ảnh nhỏ hơn")
    try:
        extension = image_extension(data)
    except UploadRejected as err:
        raise invalid(str(err)) from None
    with Image.open(io.BytesIO(data)) as image:
        width, height = ImageOps.exif_transpose(image).size
        transparent = False
        if image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info:
            transparent = image.convert("RGBA").getchannel("A").getextrema()[0] < 255
    if min(width, height) < MIN_SIDE:
        raise invalid(f"Ảnh {width}×{height} quá nhỏ: cạnh ngắn cần từ {MIN_SIDE} px")
    return extension, width, height, transparent


def _from_stock_site(url: str) -> bool:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    return any(site in host for site in STOCK_SITES)


def add(
    db: DbSession,
    storage: DirectoryStorage,
    video: Video,
    user_id: int,
    data: bytes,
    source_url: str | None = None,
) -> dict:
    """Keeps a picture with the video; the same bytes again answer the one already there. The caller commits."""
    extension, width, height, transparent = _checked(data)
    digest = hashlib.sha256(data).hexdigest()
    photos = dict(of(video.sansale))
    for media_id, item in photos.items():
        if item["sha256"] == digest and storage.exists(item["file"]):
            return public(video.id, media_id, item)
    if len(photos) >= MAX_PHOTOS:
        raise invalid(f"Video đã có {MAX_PHOTOS} ảnh, không thêm được nữa")
    warnings = [SMALL] if min(width, height) < SHARP_SIDE else []
    if source_url and _from_stock_site(source_url):
        warnings.append(WATERMARK)
    media_id = str(max((int(key) for key in photos), default=0) + 1)
    key = new_key(video.id, f"sansale-photo-{media_id}", extension)
    storage.save_bytes(key, data)
    photos[media_id] = {
        "file": key,
        "width": width,
        "height": height,
        "transparent": transparent,
        "source_url": source_url,
        "sha256": digest,
        "warnings": warnings,
    }
    video.sansale = {**video.sansale, "photos": photos}
    _keep_in_library(db, storage, video, user_id, data, extension, source_url)
    return public(video.id, media_id, photos[media_id])


def add_clip(
    db: DbSession, storage: DirectoryStorage, video: Video, user_id: int, data: bytes, start: float, seconds: float
) -> dict:
    """Keeps a short clip with the video: `seconds` (2–4) of the file from `start`, cut and re-encoded without sound
    (`clips.cut_part`) so the render plays it as it is. The same file and range again answer the one already there."""
    if not CLIP_MIN_SECONDS <= seconds <= CLIP_MAX_SECONDS:
        raise invalid(f"Đoạn clip phải dài từ {CLIP_MIN_SECONDS:g} đến {CLIP_MAX_SECONDS:g} giây")
    if start < 0:
        raise invalid("Điểm bắt đầu của đoạn clip không được âm")
    if len(data) > clips.MAX_CLIP_BYTES:
        raise invalid("Clip quá 50 MB, hãy chọn clip nhỏ hơn hoặc cắt bớt trước")
    if not clips.looks_like_clip(data[:16]):
        raise invalid("Đây không phải clip MP4, MOV hoặc WebM")
    digest = hashlib.sha256(data + f"|{start:.2f}|{seconds:.2f}".encode()).hexdigest()
    photos = dict(of(video.sansale))
    for media_id, item in photos.items():
        if item["sha256"] == digest and storage.exists(item["file"]):
            return public(video.id, media_id, item)
    if len(photos) >= MAX_PHOTOS:
        raise invalid(f"Video đã có {MAX_PHOTOS} ảnh, không thêm được nữa")
    with tempfile.TemporaryDirectory(prefix="reels_clip_") as folder:
        source, target = Path(folder) / "source", Path(folder) / "cut.mp4"
        source.write_bytes(data)
        try:
            sample = clips.probe_sample(source)
            if start + seconds > sample.seconds + 0.05:
                raise invalid(f"Clip chỉ dài {sample.seconds:.1f} giây, đoạn chọn vượt quá")
            clips.cut_part(source, sample, start, seconds, target)
            width, height = clips.size_of(target)
        except UploadRejected as err:
            raise invalid(str(err)) from None
        except clips.ClipError as err:
            raise invalid(f"Không cắt được clip: {err}") from None
        media_id = str(max((int(key) for key in photos), default=0) + 1)
        key = new_key(video.id, f"sansale-clip-{media_id}", "mp4")
        storage.save_file(key, target)
    photos[media_id] = {
        "file": key,
        "width": width,
        "height": height,
        "transparent": False,
        "kind": "video",
        "seconds": seconds,
        "source_url": None,
        "sha256": digest,
        "warnings": [],
    }
    video.sansale = {**video.sansale, "photos": photos}
    return public(video.id, media_id, photos[media_id])


def add_link(db: DbSession, storage: DirectoryStorage, video: Video, user_id: int, url: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="reels_photo_") as folder:
        try:
            found = remote_media.download(url, Path(folder))
        except remote_media.RemoteMediaError:
            raise invalid(NOT_A_PICTURE) from None
        if found.photo is None:
            raise invalid(NOT_A_PICTURE)
        return add(db, storage, video, user_id, found.photo[0], url)


def _keep_in_library(db, storage, video, user_id, data: bytes, extension: str, source_url: str | None) -> None:
    """The copy in "Kho tư liệu", in the folder of the episode's product."""
    name = db.scalar(
        select(AffiliateProduct.name)
        .join(VideoAffiliateProduct, VideoAffiliateProduct.product_id == AffiliateProduct.id)
        .where(VideoAffiliateProduct.video_id == video.id)
        .limit(1)
    )
    if name is None:
        return
    key = f"media/{secrets.token_hex(8)}.{extension}"
    storage.save_bytes(key, data)
    db.add(
        MediaItem(
            kind="photo",
            storage_key=key,
            name=name[:200],
            folder=f"San pham/{name.replace('/', ' ')[:80]}",
            source_url=source_url,
            created_by_id=user_id,
            tags=[],
        )
    )
