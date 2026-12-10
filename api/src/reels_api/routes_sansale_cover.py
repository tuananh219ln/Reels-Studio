"""A Săn Sale video's cover image: the one the render made (sansale_render.render_cover) is its thumbnail, and
"Đổi ảnh khác" replaces it with a picture of the member's own. A new render makes the designed cover again."""

from io import BytesIO

from fastapi import APIRouter, Depends, File, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session as DbSession

from .db import get_db
from .errors import ApiError
from .models import Session
from .sansale import SANSALE_KINDS
from .sessions import current_member
from .storage import DirectoryStorage, get_storage
from .uploads import read_limited
from .videos import lock_video, new_key, video_payload

router = APIRouter(prefix="/api/sansale-cover")

MAX_COVER_BYTES = 10 * 1024 * 1024
COVER_SIZE = (1080, 1920)  # 9:16, as the platforms show a reel; under YouTube's 2 MB for a thumbnail once a JPEG


def cover_jpeg(data: bytes) -> bytes:
    """The picture as a 1080x1920 JPEG (cut to 9:16 from the middle), or an ApiError when it is not an image."""
    try:
        with Image.open(BytesIO(data)) as picture:
            picture = ImageOps.exif_transpose(picture).convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise ApiError(415, "invalid_cover", "File không phải ảnh, hãy chọn ảnh JPG, PNG hoặc WebP") from None
    fitted = ImageOps.fit(picture, COVER_SIZE, Image.Resampling.LANCZOS)
    out = BytesIO()
    fitted.save(out, "JPEG", quality=88)
    return out.getvalue()


@router.post("/{video_id}")
def change_cover(
    video_id: int,
    file: UploadFile = File(...),
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    data = read_limited(file, MAX_COVER_BYTES, "Ảnh bìa quá 10 MB, hãy chọn ảnh nhỏ hơn")
    jpeg = cover_jpeg(data)
    video = lock_video(db, video_id)
    if video.kind not in SANSALE_KINDS:
        raise ApiError(409, "not_sansale", "Chỉ video Săn Sale mới đổi được ảnh bìa ở đây")
    old = video.thumbnail_key
    video.thumbnail_key = new_key(video.id, "thumb", "jpg")
    storage.save_bytes(video.thumbnail_key, jpeg)
    db.commit()
    if old:
        storage.delete(old)
    return video_payload(db, video)
