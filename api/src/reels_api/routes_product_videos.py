""" "Tạo video nháp" on an affiliate product (docs/decisions/2026-11-30-product-video-draft.md): a video with the scenes
of product_content.video_scenes, the product attached and its picture on every scene. No AI call and no job: nothing is
rendered until a member asks."""

import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from . import outro, product_content, product_images, remote_media
from .db import get_db
from .errors import ApiError
from .models import AffiliateProduct, Scene, Session, VideoAffiliateProduct
from .routes_videos import NewVideoBody, _store_photo, start_video
from .sessions import current_member
from .storage import DirectoryStorage, get_storage

router = APIRouter(prefix="/api/product-videos")


class ProductVideoBody(BaseModel):
    product_id: int
    again: bool = False  # true: make another one although the product has a video


@router.post("", status_code=201)
def create_from_product(
    body: ProductVideoBody,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    """A draft video of a product of mine. `warnings` says what is still to do."""
    # Locked: two presses cannot make two videos of one product.
    product = db.get(AffiliateProduct, body.product_id, with_for_update=True)
    if product is None:
        raise ApiError(404, "product_not_found", "Không tìm thấy sản phẩm (có thể đã bị xóa)")
    if product.created_by_id != me.user_id:
        raise ApiError(403, "not_owner", "Chỉ tạo video từ sản phẩm trong kho của bạn")
    if reason := product_content.problem(product):
        raise ApiError(409, "product_not_ready", reason)
    if not body.again and product_content.states(db, [product.id])[product.id]["video"] != "none":
        raise ApiError(409, "video_exists", f"“{product.name}” đã có video: chỉ tạo thêm khi bạn chọn tạo lại")
    title, scenes = product_content.video_scenes(product)
    new = NewVideoBody(
        topic=title.text,
        knowledge_topic_id=product.knowledge_topic_id,
        mode="manual",
        source_note=f"Sản phẩm: {product.name}",
    )
    video = start_video(new, me, db, hand=(title, scenes))
    video.caption = product_content.caption(product)
    db.add(VideoAffiliateProduct(video_id=video.id, product_id=product.id))
    video_id = video.id
    warnings = []
    if not product.hook or not any(product.benefits or []):
        warnings.append("Sheet chưa đủ Hook và lợi ích: thêm cảnh và caption, hoặc nhờ Claude viết tiếp")
    db.commit()
    warnings.extend(_product_photo(db, storage, product, video_id))
    return {"id": video_id, "warnings": warnings}


def _picture(storage: DirectoryStorage, product: AffiliateProduct) -> tuple[bytes, str, str]:
    """The product's picture, its file type and where it came from: the app's own copy when it is of the present link,
    else the link downloaded. Raises RemoteMediaError."""
    if product.image_key and product.image_from == product.image_url:
        key = product_images.key_of(product.image_key, product_images.LARGE)
        if storage.exists(key):
            return storage.path(key).read_bytes(), "webp", product.image_url or "upload"
    if not product.image_url:
        raise remote_media.RemoteMediaError("Không đọc được ảnh đã lưu")
    with tempfile.TemporaryDirectory(prefix="reels_product_") as folder:
        media = remote_media.download(product.image_url, Path(folder))
        if media.photo is None:
            raise remote_media.RemoteMediaError("Link này không phải ảnh")
        data, extension = media.photo
        return data, extension, product.image_url


def _product_photo(db: DbSession, storage: DirectoryStorage, product: AffiliateProduct, video_id: int) -> list[str]:
    """The picture on every scene but the app's closing one. Returns what to tell the member; a picture that cannot be
    had never loses the draft."""
    if not (product.image_url or product.image_key):
        return ["Sản phẩm chưa có ảnh: chọn ảnh cho từng cảnh"]
    try:
        data, extension, source = _picture(storage, product)
        found = db.scalars(select(Scene).where(Scene.video_id == video_id).order_by(Scene.position, Scene.id))
        for scene_id in [scene.id for scene in found if not outro.is_outro(scene)]:
            _store_photo(db, storage, scene_id, data, extension, source)
    except remote_media.RemoteMediaError as err:
        db.rollback()
        return [f"Chưa gắn được ảnh sản phẩm: {err}"]
    except ApiError as err:
        db.rollback()
        return [f"Chưa gắn được ảnh sản phẩm: {err.message}"]
    return []
