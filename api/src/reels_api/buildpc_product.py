"""A "Săn Sale Build PC" episode made from a product of the team's Shopee stock (docs/decisions/2026-12-04-buildpc-from-
product.md): the product is attached to the video as for any video (its link goes in the comment), and its picture is
put on the scenes that show a photo, so the member does not search for it again."""

from sqlalchemy.orm import Session as DbSession

from . import affiliate, buildpc_scenes, product_images
from .errors import ApiError
from .models import AffiliateProduct, Scene, Video, VideoAffiliateProduct
from .storage import DirectoryStorage
from .videos import new_key


def load(db: DbSession, product_id: int, platform: str = "facebook") -> AffiliateProduct:
    """The product to attach, or ApiError saying why it cannot be: it must exist, be approved and still meet the rules,
    and belong to the platform the video's Pages post on (`platform`: a new video posts on Facebook, whose products are
    Shopee's)."""
    product = db.get(AffiliateProduct, product_id)
    if product is None:
        raise ApiError(404, "product_not_found", "Không tìm thấy sản phẩm (có thể đã bị xóa)")
    if not affiliate.usable(product):
        raise ApiError(409, "product_not_approved", "Chỉ gắn được sản phẩm đã duyệt và còn đạt tiêu chí")
    if product.platform != affiliate.PRODUCT_PLATFORM[platform]:
        raise ApiError(409, "wrong_platform", "Sản phẩm không cùng nền tảng với video")
    return product


def attach(
    db: DbSession,
    storage: DirectoryStorage,
    video: Video,
    scenes: list[tuple[Scene, str]],
    product: AffiliateProduct,
) -> None:
    """Attaches `product` to the video and gives its picture to every scene that shows one (`scenes`: each scene row
    with its template id). A product without a picture yet leaves those scenes empty, to be filled by hand."""
    db.add(VideoAffiliateProduct(video_id=video.id, product_id=product.id))
    if not product.image_key:
        return
    source = product_images.key_of(product.image_key, product_images.LARGE)
    if not storage.exists(source):
        return
    for scene, template_id in scenes:
        if template_id not in buildpc_scenes.NEEDS_PHOTO:
            continue
        key = new_key(video.id, f"scene-{scene.id}", "webp")
        storage.save_file(key, storage.path(source))
        scene.image_key, scene.image_source, scene.image_error = key, "upload", None
