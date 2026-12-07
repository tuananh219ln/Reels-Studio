"""The app's own copy of a product's picture (docs/decisions/2026-11-30-product-images.md).

`image_url` is where the picture comes from: the member's sheet, Shopee's API or a link they pasted. A seller's CDN
link can expire or refuse to be shown on another site, so the worker downloads it once and keeps it as WebP in three
sizes; a member may also upload one. Only the picture a product already names is fetched, never a product page. A link
that cannot be had is tried MAX_TRIES times, RETRY_AFTER apart, then waits for another link."""

import io
import logging
import secrets
import tempfile
from datetime import timedelta
from pathlib import Path

from PIL import Image, ImageOps
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import object_session, sessionmaker

from . import remote_media
from .models import AffiliateProduct, Video, VideoAffiliateProduct
from .sessions import now
from .storage import DirectoryStorage, get_storage
from .uploads import UploadRejected, image_extension

log = logging.getLogger("reels_api.product_images")

# The row's picture (shown at 56px), the same for a sharper screen, and the one that opens large.
SQUARES = (96, 256)
LARGE = "large"
LARGE_SIDE = 1080
SIZES = (*map(str, SQUARES), LARGE)
MAX_TRIES = 3
RETRY_AFTER = timedelta(minutes=10)
BATCH = 3  # pictures a round of the worker, which runs between jobs


class PictureError(Exception):
    """Why a picture cannot be kept, shown to members."""


def key_of(image_key: str, size: str) -> str:
    return f"{image_key}-{size}.webp"


def _webp(picture: Image.Image) -> bytes:
    out = io.BytesIO()
    picture.save(out, "WEBP", quality=85)
    return out.getvalue()


def _rendered(data: bytes) -> dict[str, bytes]:
    """The photo in every size: the squares hold the whole picture on white, so no product is cut off."""
    try:
        image_extension(data)  # a JPG, PNG or WebP Pillow can read, and not a decompression bomb
    except UploadRejected as err:
        raise PictureError(str(err)) from None
    with Image.open(io.BytesIO(data)) as raw:
        picture = ImageOps.exif_transpose(raw).convert("RGBA")
    picture = Image.alpha_composite(Image.new("RGBA", picture.size, "white"), picture).convert("RGB")
    made = {
        str(side): _webp(ImageOps.pad(picture, (side, side), Image.Resampling.LANCZOS, color="white"))
        for side in SQUARES
    }
    picture.thumbnail((LARGE_SIDE, LARGE_SIDE), Image.Resampling.LANCZOS)
    made[LARGE] = _webp(picture)
    return made


def delete_files(storage: DirectoryStorage, image_key: str | None) -> None:
    for size in SIZES if image_key else ():
        storage.delete(key_of(image_key, size))


def save(storage: DirectoryStorage, product: AffiliateProduct, data: bytes) -> str | None:
    """Keeps `data` as the product's picture, taken from its present link. Returns the key of the copy it replaces, for
    the caller to delete once committed. Raises PictureError."""
    made = _rendered(data)
    image_key = f"products/{product.id}/{secrets.token_hex(6)}"
    for size, content in made.items():
        storage.save_bytes(key_of(image_key, size), content)
    old, product.image_key = product.image_key, image_key
    product.image_from, product.image_error, product.image_updated_at = product.image_url, None, now()
    if db := object_session(product):
        _show_in_videos(db, product)
    return old


def _show_in_videos(db: DbSession, product: AffiliateProduct) -> None:
    """A Săn Sale video made while the product had no picture names none (`photo`): it takes this one, as it would
    have had the picture been there then. A video that already names a picture or has its own keeps it."""
    from .sansale import SANSALE_KINDS

    videos = db.scalars(
        select(Video)
        .join(VideoAffiliateProduct, VideoAffiliateProduct.video_id == Video.id)
        .where(VideoAffiliateProduct.product_id == product.id, Video.kind.in_(SANSALE_KINDS))
    )
    for video in videos:
        episode = (video.sansale or {}).get("episode")
        if episode is None or episode.get("photo") is not None or episode.get("photo_media") is not None:
            continue
        video.sansale = {**video.sansale, "episode": {**episode, "photo": product.id}}


def change_link(product: AffiliateProduct, url: str | None) -> str | None:
    """A member's own link for the picture (None: no picture): the worker fetches it afresh, even the same link again.
    Returns the key of a copy to delete once committed."""
    old = None
    product.image_url = url
    product.image_from = product.image_tried_url = product.image_error = None
    product.image_tries = 0
    if url is None:
        old, product.image_key, product.image_updated_at = product.image_key, None, now()
    return old


def waiting(product: AffiliateProduct) -> bool:
    """Whether the worker still means to fetch the product's link."""
    if not product.image_url or product.image_url == product.image_from:
        return False
    return product.image_url != product.image_tried_url or product.image_tries < MAX_TRIES


def due(db: DbSession) -> list[int]:
    product = AffiliateProduct
    return list(
        db.scalars(
            select(product.id)
            .where(
                product.image_url.is_not(None),
                product.image_url.is_distinct_from(product.image_from),
                or_(
                    product.image_url.is_distinct_from(product.image_tried_url),
                    and_(product.image_tries < MAX_TRIES, product.image_tried_at <= now() - RETRY_AFTER),
                ),
            )
            .order_by(product.image_tried_at.nulls_first(), product.id)
            .limit(BATCH)
        )
    )


def fetch(factory: sessionmaker, storage: DirectoryStorage, product_id: int) -> None:
    """Download one product's picture. The try is counted before the download, so a worker that dies in it does not
    try for ever; no transaction is open while the other site answers."""
    with factory() as db:
        product = db.get(AffiliateProduct, product_id, with_for_update=True)
        if product is None or not waiting(product):
            return
        url = product.image_url
        if product.image_tried_url != url:
            product.image_tries = 0
        product.image_tried_url, product.image_tried_at = url, now()
        product.image_tries += 1
        db.commit()
    data, error = None, None
    try:
        with tempfile.TemporaryDirectory(prefix="reels_product_") as folder:
            media = remote_media.download(url, Path(folder))
            if media.photo is None:
                raise PictureError("Link này không phải ảnh")
            data = media.photo[0]
    except (remote_media.RemoteMediaError, PictureError) as err:
        error = str(err)
    with factory() as db:
        product = db.get(AffiliateProduct, product_id, with_for_update=True)
        # Deleted, or given another link, while this one was downloaded.
        if product is None or product.image_url != url:
            return
        old = None
        if error is None:
            try:
                old = save(storage, product, data)
            except PictureError as err:
                error = str(err)
        if error is not None:
            product.image_error = error
            log.warning("Could not keep the picture of product %s: %s", product_id, error)
        db.commit()
    delete_files(storage, old)


def run_due(factory: sessionmaker) -> None:
    """One round of the worker. Nothing here may stop the queue: a failure is logged and the next round goes on."""
    try:
        with factory() as db:
            ids = due(db)
    except Exception:
        log.exception("Could not look for product pictures")
        return
    for product_id in ids:
        try:
            fetch(factory, get_storage(), product_id)
        except Exception:
            log.exception("Could not fetch the picture of product %s", product_id)
