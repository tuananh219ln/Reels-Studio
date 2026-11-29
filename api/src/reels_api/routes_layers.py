"""Text, sticker and photo layers over a scene ("Chữ & sticker" in the studio, "Ảnh món" on a scene of a
"Video xuyên suốt", "Ảnh chèn nửa khung" on any scene), each saved on its own like the scene fields.

The picture of a layer is drawn by the render core (reels_render.layers), so the studio's phone shows exactly what
the MP4 overlays. "Ảnh món" shows its scene's own photo, so every way of choosing a scene's photo chooses it. A
inset photo ("Ảnh chèn", style "half") has a photo of its own, from the member's computer, the library or a link; it
is a square `height` percent of the frame's height on each side (30-45%, narrower than the frame), so only its place
down the frame, its size, its start and its seconds change: the server keeps it centred across and inside the frame
whatever it is sent. A new one is laid out across the frame under the scene's text instead (reels_render.inset,
2026-11-29): its size, margin, cut and a place set by hand are the `inset_*` fields; the square above is what an older
one, and every one on the last scene, is drawn as. Only a "Video xuyên suốt" takes one (owner's
choice, 2026-11-09): on a slide video the scene's photo already fills the frame.
"""

import io
import math
import tempfile
import unicodedata
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from reels_render.inset import AUTO, FITS, LAYOUTS, MANUAL
from reels_render.layers import (
    ANIMATIONS,
    CARD,
    CARD_TOP_DEFAULT,
    CARD_WIDTH_DEFAULT,
    CARD_WIDTH_MAX,
    CARD_WIDTH_MIN,
    HALF,
    HALF_HEIGHT_DEFAULT,
    HALF_HEIGHT_MAX,
    HALF_HEIGHT_MIN,
    HALF_X,
    PHOTO_SHAPES,
    SIZES,
    STICKERS,
    TEXT_STYLES,
    Layer,
    half_height,
    half_y,
    render_inset,
    render_layer,
)
from reels_render.textbox import FRAME_HEIGHT, FRAME_WIDTH

from . import remote_media, video_options
from .db import get_db
from .errors import ApiError
from .models import MediaItem, Scene, SceneLayer, Session, Video
from .routes_videos import IMAGE_TYPES, MAX_VOICE_LENGTH
from .sessions import current_member
from .storage import DirectoryStorage, get_storage
from .uploads import MAX_IMAGE_BYTES, UploadRejected, image_extension, read_limited
from .videos import (
    INSET_FIELDS,
    ensure_unlocked,
    half_layer,
    inset_plan,
    is_backdrop,
    is_card_layer,
    is_half_layer,
    is_placed,
    layer_photo_key,
    lock_scene,
    new_key,
    photo_layer,
    video_payload,
)

router = APIRouter(prefix="/api/layers")

MAX_TEXT_LENGTH = 200
MAX_START = 60
MIN_SECONDS, MAX_SECONDS = 0.3, 60
FIELDS = ("kind", "text", "sticker", "start", "seconds", "x", "y", "size", "style", "animation", "height")
KINDS = ("text", "sticker", "photo")
KIND_ERROR = 'Loại lớp phải là "text", "sticker" hoặc "photo"'
TITLE_ERROR = "Cảnh tiêu đề không có lớp chữ, sticker hay ảnh: nó là ảnh bìa của video"
HALF_SECONDS = MAX_SECONDS  # a new half-frame photo's: to the end of its scene
ONE_PHOTO_ERROR = "Cảnh này đã có ảnh món hoặc ảnh chèn: xoá lớp ảnh đó trước"
SLIDES_ERROR = "Ảnh chèn chỉ dùng cho Video xuyên suốt: đổi Kiểu video trước"


class LayerBody(BaseModel):
    kind: object = None
    text: object = None
    sticker: object = None
    start: object = None
    seconds: object = None
    x: object = None
    y: object = None
    size: object = None
    style: object = None
    animation: object = None
    height: object = None
    inset_layout: object = None
    inset_width_pct: object = None
    inset_gap_px: object = None
    inset_fit: object = None
    inset_crop_pct: object = None
    inset_top_px: object = None


class NewLayerBody(LayerBody):
    scene_id: int


def invalid(message: str) -> ApiError:
    return ApiError(422, "invalid_value", message)


def as_layer(row: SceneLayer, image=None) -> Layer:
    return Layer(
        kind=row.kind,
        text=row.text,
        sticker=row.sticker,
        start=row.start,
        seconds=row.seconds,
        x=row.x,
        y=row.y,
        size=row.size,
        style=row.style,
        animation=row.animation,
        image=image,
        height=row.height,
    )


def _number(value: object, label: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise invalid(f"{label} phải là số")
    if not low <= value <= high:
        raise invalid(f"{label} phải từ {low:g} đến {high:g}")
    return value


def _preset(value: object, presets: dict, label: str) -> str:
    if not isinstance(value, str) or value not in presets:
        raise invalid(f"{label} không hợp lệ: {value!r}")
    return value


def _apply_card(row: SceneLayer, body: LayerBody) -> None:
    """A card ("Thẻ"): only its top edge (`y`), its width percent (`height`), its start and its seconds change; it stays
    centred across and just appears."""
    for field in body.model_fields_set & set(FIELDS):
        value = getattr(body, field)
        if field == "y":
            row.y = round(_number(value, "Vị trí mép trên của thẻ", 0, FRAME_HEIGHT - 1))
        elif field == "height":
            row.height = round(_number(value, "Cỡ thẻ (% chiều rộng khung)", CARD_WIDTH_MIN, CARD_WIDTH_MAX))
        elif field == "start":
            row.start = round(_number(value, "Giây bắt đầu", 0, MAX_START), 2)
        elif field == "seconds":
            row.seconds = round(_number(value, "Số giây", MIN_SECONDS, MAX_SECONDS), 2)
    row.x = FRAME_WIDTH // 2


def _apply_inset(row: SceneLayer, body: LayerBody) -> None:
    """An inset photo's full-width layout: naming any of its fields lays an older square one out too. A top edge sets
    it by hand; "auto" lets that go. A null size, margin, fit or cut is the default again; a null layout is the square
    again (what the studio's "Hoàn tác" sends)."""
    sent = {name: getattr(body, name) for name in body.model_fields_set & set(INSET_FIELDS)}
    if not sent:
        return
    layout = sent.get("inset_layout")
    square = "inset_layout" in sent and layout is None
    if layout is not None and layout not in LAYOUTS:
        raise invalid('Bố cục ảnh chèn phải là "auto" hoặc "manual"')
    if (top := sent.get("inset_top_px")) is not None:
        if layout == AUTO or square:
            raise invalid("Ảnh chèn tự căn không nhận mép trên: bỏ inset_top_px hoặc đặt tay")
        row.inset_top_px = round(_number(top, "Mép trên của ảnh chèn", 0, FRAME_HEIGHT - 1))
        layout = MANUAL
    layout = None if square else layout or row.inset_layout or AUTO
    if layout == MANUAL and row.inset_top_px is None:
        raise invalid("Đặt ảnh chèn bằng tay cần mép trên (inset_top_px)")
    if layout != MANUAL:
        row.inset_top_px = None
    row.inset_layout = layout
    for name, (low, high) in video_options.INSET_LIMITS.items():
        if name in sent:
            value = sent[name]
            label = video_options.LABELS[name]
            setattr(row, name, None if value is None else round(_number(value, label, low, high)))
    if "inset_fit" in sent:
        value = sent["inset_fit"]
        row.inset_fit = None if value is None else _preset(value, dict.fromkeys(FITS), "Khung ảnh")
    if "inset_crop_pct" in sent:
        value = sent["inset_crop_pct"]
        row.inset_crop_pct = None if value is None else round(_number(value, "Vị trí cắt", 0, 100), 1)


def _apply(row: SceneLayer, body: LayerBody) -> None:
    """Checks and sets every field the body names, then that the layer can be drawn."""
    if is_card_layer(row):
        _apply_card(row, body)
        return
    half = is_half_layer(row)
    if half:
        _apply_inset(row, body)
    if half and "height" in body.model_fields_set:
        # Taller or shorter, it keeps the edge it is flush with (the top, the bottom, or the middle).
        value = body.height
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise invalid("Chiều cao ảnh chèn phải là số")
        if not HALF_HEIGHT_MIN <= value <= HALF_HEIGHT_MAX:
            raise invalid(f"Chiều cao ảnh chèn phải từ {HALF_HEIGHT_MIN}% đến {HALF_HEIGHT_MAX}% khung")
        before = half_height(row.height)
        row.height = round(value)
        if row.y - before // 2 <= 0:
            row.y = half_y(0, row.height)
        elif row.y + before // 2 >= FRAME_HEIGHT:
            row.y = half_y(FRAME_HEIGHT, row.height)
        else:
            row.y = half_y(row.y, row.height)
    # The kind first: what a style means depends on it.
    for field in sorted(body.model_fields_set & set(FIELDS), key=lambda name: name != "kind"):
        value = getattr(body, field)
        if half and field in ("x", "y"):
            # Centred across, kept between flush with the top edge and flush with the bottom edge.
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise invalid("Vị trí phải là số")
            row.x = HALF_X
            if field == "y":
                row.y = half_y(value, row.height)
        elif half and field in ("size", "style", "animation", "height"):
            # Its size and look are fixed and it just appears: these stay as they are.
            continue
        elif field == "kind":
            if value not in KINDS:
                raise invalid(KIND_ERROR)
            row.kind = value
        elif field == "text":
            if not isinstance(value, str):
                raise invalid("Chữ của lớp phải là chuỗi")
            value = unicodedata.normalize("NFC", value.replace("\r\n", "\n")).strip()
            if len(value) > MAX_TEXT_LENGTH:
                raise invalid(f"Chữ của lớp dài quá {MAX_TEXT_LENGTH} ký tự")
            row.text = value
        elif field == "sticker":
            # Empty on a text layer; a sticker layer without one is refused below.
            row.sticker = "" if value == "" else _preset(value, STICKERS, "Sticker")
        elif field == "start":
            row.start = round(_number(value, "Giây bắt đầu", 0, MAX_START), 2)
        elif field == "seconds":
            row.seconds = round(_number(value, "Số giây", MIN_SECONDS, MAX_SECONDS), 2)
        elif field in ("x", "y"):
            limit = FRAME_WIDTH if field == "x" else FRAME_HEIGHT
            setattr(row, field, round(_number(value, "Vị trí", 0, limit)))
        elif field == "size":
            row.size = _preset(value, SIZES, "Cỡ")
        elif field == "style":
            if row.kind == "photo":
                row.style = _preset(value, PHOTO_SHAPES, "Khung ảnh")
            else:
                row.style = _preset(value, TEXT_STYLES, "Kiểu chữ")
        elif field == "animation":
            row.animation = _preset(value, ANIMATIONS, "Hiệu ứng vào")
    if row.kind == "text" and not row.text:
        raise invalid("Lớp chữ cần có chữ")
    if row.kind == "sticker" and row.sticker not in STICKERS:
        raise invalid("Sticker không hợp lệ: hãy chọn một sticker")
    if row.kind == "photo":
        # Drawn from the scene's photo, which may be chosen later (the render checks it is there), or from a
        # half-frame photo's own, stored when it was added.
        return
    try:
        render_layer(as_layer(row))
    except ValueError as err:
        raise invalid(f"Chữ của lớp không vừa: {err}") from None


def _layer(db: DbSession, layer_id: int) -> tuple:
    """The layer's scene and video locked, then the layer re-read: a teammate may have removed it meanwhile."""
    scene_id = db.scalar(select(SceneLayer.scene_id).where(SceneLayer.id == layer_id))
    if scene_id is None:
        raise ApiError(404, "layer_not_found", "Lớp này đã bị xoá")
    video, scene = lock_scene(db, scene_id)
    row = db.get(SceneLayer, layer_id)
    if row is None:
        raise ApiError(404, "layer_not_found", "Lớp này đã bị xoá")
    return video, scene, row


def _saved(db: DbSession, video) -> dict:
    db.commit()
    return video_payload(db, video)


@router.post("", status_code=201)
def add_layer(body: NewLayerBody, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    """A new layer over the scene, on top of its others; unnamed fields take the defaults (2 s, centred, fading in)."""
    video, scene = lock_scene(db, body.scene_id)
    ensure_unlocked(db, video)
    if scene.is_title:
        raise invalid(TITLE_ERROR)
    last = db.scalar(select(func.max(SceneLayer.position)).where(SceneLayer.scene_id == scene.id))
    defaults = Layer(kind="text")
    photo = body.kind == "photo"
    if photo:
        if not is_backdrop(video):
            raise invalid("Ảnh món chỉ dùng cho Video xuyên suốt: đổi Kiểu video trước")
        if any(layer.kind == "photo" for layer in scene.layers):
            raise invalid(ONE_PHOTO_ERROR)
        # Left and right by turns among the scenes with "Ảnh món", counted up to this one.
        before = db.scalar(
            select(func.count(SceneLayer.id))
            .join(Scene, Scene.id == SceneLayer.scene_id)
            .where(
                Scene.video_id == video.id,
                Scene.position < scene.position,
                SceneLayer.kind == "photo",
                SceneLayer.style != HALF,
            )
        )
        defaults = as_layer(photo_layer(before or 0))
    row = SceneLayer(
        scene_id=scene.id,
        position=(last or 0) + 1,
        kind="",
        text="",
        sticker="",
        start=defaults.start,
        seconds=defaults.seconds,
        x=defaults.x,
        y=defaults.y,
        size=defaults.size,
        style=defaults.style,
        animation=defaults.animation,
    )
    if "kind" not in body.model_fields_set:
        raise invalid(KIND_ERROR)
    _apply(row, body)
    db.add(row)
    return _saved(db, video)


@router.patch("/{layer_id}")
def patch_layer(
    layer_id: int, body: LayerBody, me: Session = Depends(current_member), db: DbSession = Depends(get_db)
) -> dict:
    video, _, row = _layer(db, layer_id)
    ensure_unlocked(db, video)
    if "kind" in body.model_fields_set and body.kind != row.kind:
        raise invalid("Không đổi được loại lớp: hãy xoá lớp rồi thêm lớp mới")
    _apply(row, body)
    return _saved(db, video)


@router.delete("/{layer_id}")
def delete_layer(
    layer_id: int,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    video, scene, row = _layer(db, layer_id)
    ensure_unlocked(db, video)
    own = row.image_key
    if is_card_layer(row):
        # Its parts were cut on this card's picture.
        scene.reveal = None
    db.delete(row)
    payload = _saved(db, video)
    # A half-frame photo's own copy goes with it, once the layer is gone.
    storage.delete(own)
    return payload


# --- "Ảnh chèn nửa khung" ---


class HalfPhotoBody(BaseModel):
    scene_id: int
    # One of the three: a photo of the team's "Kho tư liệu", a link to a photo, or the scene's own photo, shown as it
    # changes (link_scene_photo; it turns the scene's "Ảnh món", if it has one, into the half-frame photo).
    media_id: int | None = None
    url: str | None = None
    scene_photo: bool = False


def store_half_photo(
    db: DbSession, storage: DirectoryStorage, scene_id: int, data: bytes, extension: str, replace: bool = False
) -> dict:
    """An inset photo over the scene, as a copy of its own: HALF_HEIGHT_DEFAULT percent, flush with the bottom edge
    (2026-11-12), for the whole scene (the owner's choice: it shows with the narration and leaves with the scene); the render lays it under the
    scene's text and its other layers. With `replace` it takes the place of the scene's "Ảnh món"."""
    video, scene = lock_scene(db, scene_id)
    ensure_unlocked(db, video)
    if scene.is_title:
        raise invalid(TITLE_ERROR)
    if not is_backdrop(video):
        raise invalid(SLIDES_ERROR)
    key = new_key(video.id, f"layer-{scene.id}", extension)
    for layer in [layer for layer in scene.layers if layer.kind == "photo"]:
        if is_half_layer(layer):
            # The scene's inset takes this photo in place of the one it shows (its scene's, or a copy of its own,
            # let go once saved), keeping its place, size and seconds: one photo layer per scene.
            dropped, layer.image_key = layer.image_key, key
            layer.inset_crop_pct = None  # the cut was chosen on the old photo
            storage.save_bytes(key, data)
            try:
                payload = _saved(db, video)
            except Exception:
                storage.delete(key)
                raise
            storage.delete(dropped)
            return payload
        if not replace:
            raise invalid(ONE_PHOTO_ERROR)
        scene.layers.remove(layer)
        db.delete(layer)
    last = db.scalar(select(func.max(SceneLayer.position)).where(SceneLayer.scene_id == scene.id))
    db.add(
        SceneLayer(
            scene_id=scene.id,
            position=(last or 0) + 1,
            kind="photo",
            text="",
            sticker="",
            # Shown with the scene's narration until the next scene comes in, whatever the narration's length
            # becomes: the render stops every layer at its scene's end, as for "Ảnh món".
            start=0,
            seconds=HALF_SECONDS,
            x=HALF_X,
            y=half_y(FRAME_HEIGHT, HALF_HEIGHT_DEFAULT),
            height=HALF_HEIGHT_DEFAULT,
            size="medium",
            style=HALF,
            animation="none",
            image_key=key,
            inset_layout=AUTO,
        )
    )
    storage.save_bytes(key, data)
    try:
        return _saved(db, video)
    except Exception:
        storage.delete(key)
        raise


def link_scene_photo(db: DbSession, storage: DirectoryStorage, scene_id: int) -> dict:
    """The scene's half-frame photo shows the scene's own photo, as "Ảnh món" did (owner's choice, 2026-11-09), so
    every picture tool of the scene (stock search, upload, library, link, AI photo, crop, retouch) finds and edits it:
    one with a photo of its own lets that copy go, an "Ảnh món" becomes one, and a scene without either gets a new one
    (blocking the render until the scene has a photo)."""
    video, scene = lock_scene(db, scene_id)
    ensure_unlocked(db, video)
    if scene.is_title:
        raise invalid(TITLE_ERROR)
    if not is_backdrop(video):
        raise invalid(SLIDES_ERROR)
    dropped = None
    half = next((layer for layer in scene.layers if is_half_layer(layer)), None)
    if half is not None:
        if half.image_key:
            half.inset_crop_pct = None  # the cut was chosen on its own photo
        dropped, half.image_key = half.image_key, None
    else:
        for layer in [layer for layer in scene.layers if layer.kind == "photo"]:
            scene.layers.remove(layer)
            db.delete(layer)
        last = db.scalar(select(func.max(SceneLayer.position)).where(SceneLayer.scene_id == scene.id))
        row = half_layer()
        row.position = (last or 0) + 1
        scene.layers.append(row)
    payload = _saved(db, video)
    storage.delete(dropped)
    return payload


@router.post("/half-photo", status_code=201)
def add_half_photo(
    body: HalfPhotoBody,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    """A half-frame photo from the library (`media_id`), from a link to a photo (`url`), or showing the scene's own
    photo (`scene_photo`: link_scene_photo)."""
    url = (body.url or "").strip()
    if [body.media_id is not None, bool(url), body.scene_photo].count(True) != 1:
        raise invalid("Chọn một ảnh: từ kho tư liệu, một link ảnh hoặc ảnh của cảnh")
    if body.scene_photo:
        return link_scene_photo(db, storage, body.scene_id)
    if body.media_id is not None:
        item = db.get(MediaItem, body.media_id)
        if item is None:
            raise ApiError(404, "media_not_found", "Không tìm thấy tư liệu (có thể đã bị xoá)")
        if item.kind != "photo":
            raise invalid("Tư liệu này là video: ảnh chèn cần một ảnh")
        if not storage.exists(item.storage_key):
            raise ApiError(404, "media_not_found", "File của tư liệu không còn trên máy chủ")
        data = storage.path(item.storage_key).read_bytes()
        return store_half_photo(db, storage, body.scene_id, data, item.storage_key.rsplit(".", 1)[-1])
    # Checked before the download, and again when it is saved: no row lock is held while the other site answers.
    video, _ = lock_scene(db, body.scene_id)
    ensure_unlocked(db, video)
    db.rollback()
    with tempfile.TemporaryDirectory(prefix="reels_layer_") as folder:
        try:
            media = remote_media.download(url, Path(folder))
        except remote_media.RemoteMediaError as err:
            raise invalid(str(err)) from None
    if media.photo is None:
        raise invalid("Link này là video: ảnh chèn cần một ảnh")
    data, extension = media.photo
    return store_half_photo(db, storage, body.scene_id, data, extension)


@router.post("/half-photo/upload", status_code=201)
def upload_half_photo(
    scene_id: int = Form(...),
    file: UploadFile = File(...),
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    """A half-frame photo from the member's computer."""
    data = read_limited(file, MAX_IMAGE_BYTES, "Ảnh quá 15 MB, hãy chọn ảnh nhỏ hơn")
    try:
        extension = image_extension(data)
    except UploadRejected as err:
        raise ApiError(415, "invalid_image", str(err)) from None
    return store_half_photo(db, storage, scene_id, data, extension)


@router.get("/stickers/{name}.png")
def sticker_image(name: str, me: Session = Depends(current_member)) -> Response:
    """A sticker at its small size, for the studio's list to pick one from."""
    if name not in STICKERS:
        raise ApiError(404, "sticker_not_found", "Không có sticker này")
    buffer = io.BytesIO()
    render_layer(Layer(kind="sticker", sticker=name, size="small")).save(buffer, "PNG")
    return Response(buffer.getvalue(), media_type="image/png", headers={"Cache-Control": "private, max-age=86400"})


@router.get("/{layer_id}/image.png")
def layer_image(
    layer_id: int,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> Response:
    """The layer's picture exactly as the render overlays it (transparent around it)."""
    row = db.get(SceneLayer, layer_id)
    scene = db.get(Scene, row.scene_id) if row is not None else None
    if scene is None:
        raise ApiError(404, "layer_not_found", "Lớp này đã bị xoá")
    image = None
    if row.kind == "photo":
        key = layer_photo_key(row)
        if not key or not storage.exists(key):
            missing = (
                "Ảnh thẻ không còn trên máy chủ"
                if is_card_layer(row)
                else "Ảnh chèn không còn trên máy chủ"
                if is_half_layer(row)
                else "Cảnh chưa có ảnh cho ảnh món"
            )
            raise ApiError(404, "photo_not_found", missing)
        image = storage.path(key)
    video = db.get(Video, scene.video_id)
    buffer = io.BytesIO()
    try:
        if image is not None and is_placed(video, scene, row):
            if (plan := inset_plan(storage, video, scene, row)) is None:
                raise ValueError("ảnh hỏng hoặc không đọc được")
            picture = render_inset(image, plan)
        else:
            # Drawn like the render draws it: a text layer's letters in the video's scenes' "Dạng chữ".
            picture = render_layer(as_layer(row, image), video_options.text_case(video, False))
    except ValueError as err:
        raise ApiError(422, "photo_unreadable", f"Không vẽ được ảnh món: {err}") from None
    picture.save(buffer, "PNG")
    return Response(buffer.getvalue(), media_type="image/png", headers={"Cache-Control": "private, max-age=3600"})


@router.get("/{layer_id}/photo")
def layer_photo(
    layer_id: int,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> FileResponse:
    """The whole photo a photo layer shows, uncut: the page cuts it itself while an inset photo is being placed."""
    row = db.get(SceneLayer, layer_id)
    key = layer_photo_key(row) if row is not None else None
    if not key or not storage.exists(key):
        raise ApiError(404, "photo_not_found", "Ảnh của lớp không còn trên máy chủ")
    media_type = IMAGE_TYPES.get(key.rsplit(".", 1)[-1], "application/octet-stream")
    return FileResponse(storage.path(key), media_type=media_type, headers={"Cache-Control": "private, max-age=3600"})


# --- "Thẻ" (a screenshot card over the scene's picture) and "Hiện dần" ---

MAX_REVEAL_PARTS = 12
CARD_ONLY_PHOTO = "Thẻ cần một ảnh, không phải video"


class CardBody(BaseModel):
    scene_id: int
    # One of the two: a photo of the team's "Kho tư liệu" or a link to a photo.
    media_id: int | None = None
    url: str | None = None
    top: object = None  # its top edge in the frame, pixels; a new card's CARD_TOP_DEFAULT
    width: object = None  # its width in percent of the frame's width; a new card's CARD_WIDTH_DEFAULT


def store_card(
    db: DbSession, storage: DirectoryStorage, scene_id: int, data: bytes, extension: str, top: object, width: object
) -> dict:
    """The scene's card ("Thẻ"): a copy of the picture of its own, whole, centred across and hung from `top`, for the
    whole scene, under its text; on a slide video as on a backdrop. A scene has one: a new picture takes the old one's
    place (keeping its place and size unless given) and drops its "Hiện dần", whose parts were cut on the old one."""
    video, scene = lock_scene(db, scene_id)
    ensure_unlocked(db, video)
    if scene.is_title:
        raise invalid(TITLE_ERROR)
    try:
        with Image.open(io.BytesIO(data)) as picture:
            picture.verify()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise invalid("Ảnh thẻ hỏng hoặc không đọc được") from None
    key = new_key(video.id, f"card-{scene.id}", extension)
    card = next((layer for layer in scene.layers if is_card_layer(layer)), None)
    dropped = None
    if card is None:
        last = db.scalar(select(func.max(SceneLayer.position)).where(SceneLayer.scene_id == scene.id))
        card = SceneLayer(
            scene_id=scene.id,
            position=(last or 0) + 1,
            kind="photo",
            text="",
            sticker="",
            start=0,
            seconds=MAX_SECONDS,  # to the end of its scene: the render stops every layer there
            x=FRAME_WIDTH // 2,
            y=CARD_TOP_DEFAULT,
            height=CARD_WIDTH_DEFAULT,
            size="medium",
            style=CARD,
            animation="none",
        )
        db.add(card)
    else:
        dropped = card.image_key
        scene.reveal = None
    card.image_key = key
    _apply_card(
        card, LayerBody(**{name: value for name, value in (("y", top), ("height", width)) if value is not None})
    )
    storage.save_bytes(key, data)
    try:
        payload = _saved(db, video)
    except Exception:
        storage.delete(key)
        raise
    storage.delete(dropped)
    return payload


@router.post("/card", status_code=201)
def add_card(
    body: CardBody,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    """The scene's card from the library (`media_id`) or from a link to a photo (`url`)."""
    url = (body.url or "").strip()
    if [body.media_id is not None, bool(url)].count(True) != 1:
        raise invalid("Chọn một ảnh cho thẻ: từ kho tư liệu hoặc một link ảnh")
    if body.media_id is not None:
        item = db.get(MediaItem, body.media_id)
        if item is None:
            raise ApiError(404, "media_not_found", "Không tìm thấy tư liệu (có thể đã bị xoá)")
        if item.kind != "photo":
            raise invalid(CARD_ONLY_PHOTO)
        if not storage.exists(item.storage_key):
            raise ApiError(404, "media_not_found", "File của tư liệu không còn trên máy chủ")
        data = storage.path(item.storage_key).read_bytes()
        return store_card(db, storage, body.scene_id, data, item.storage_key.rsplit(".", 1)[-1], body.top, body.width)
    # Checked before the download, and again when it is saved: no row lock is held while the other site answers.
    video, _ = lock_scene(db, body.scene_id)
    ensure_unlocked(db, video)
    db.rollback()
    with tempfile.TemporaryDirectory(prefix="reels_card_") as folder:
        try:
            media = remote_media.download(url, Path(folder))
        except remote_media.RemoteMediaError as err:
            raise invalid(str(err)) from None
    if media.photo is None:
        raise invalid(CARD_ONLY_PHOTO)
    data, extension = media.photo
    return store_card(db, storage, body.scene_id, data, extension, body.top, body.width)


class RevealPart(BaseModel):
    # Where this part ends, either as the row of the card's own picture (`cut_y`, the assistant's, read off the picture)
    # or as a fraction of its height (`until`, the studio's, from a click on the card); the last part: its bottom.
    cut_y: int | None = None
    until: float | None = None
    text: str = ""  # what the narration reads while this part comes in


class RevealBody(BaseModel):
    scene_id: int
    parts: list[RevealPart]  # empty: the card shows whole again


@router.post("/card/upload", status_code=201)
def upload_card(
    scene_id: int = Form(...),
    file: UploadFile = File(...),
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    """The scene's card from the member's computer."""
    data = read_limited(file, MAX_IMAGE_BYTES, "Ảnh quá 15 MB, hãy chọn ảnh nhỏ hơn")
    try:
        extension = image_extension(data)
    except UploadRejected as err:
        raise ApiError(415, "invalid_image", str(err)) from None
    return store_card(db, storage, scene_id, data, extension, None, None)


@router.put("/card/reveal")
def set_card_reveal(
    body: RevealBody,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    """ "Hiện dần": the scene's card shown part by part from the top, each part coming in as the narration reaches its
    words (videos.reveal_steps). The scene's narration becomes the parts' texts in order, so the words line up with
    the parts; fewer than two parts turn it off, and the narration stays as it is."""
    video, scene = lock_scene(db, body.scene_id)
    ensure_unlocked(db, video)
    card = next((layer for layer in scene.layers if is_card_layer(layer)), None)
    if card is None or not card.image_key or not storage.exists(card.image_key):
        raise invalid("Cảnh này chưa có thẻ: gắn ảnh thẻ trước")
    if not body.parts:
        scene.reveal = None
        return _saved(db, video)
    if not 2 <= len(body.parts) <= MAX_REVEAL_PARTS:
        raise invalid(f"Hiện dần cần từ 2 đến {MAX_REVEAL_PARTS} phần")
    with Image.open(storage.path(card.image_key)) as picture:
        height = ImageOps.exif_transpose(picture).height
    texts = [unicodedata.normalize("NFC", " ".join(part.text.split())) for part in body.parts]
    if video.voice_enabled and not all(texts):
        raise invalid("Mỗi phần cần lời đọc của phần đó")
    parts, last = [], 0.0
    for number, part in enumerate(body.parts, start=1):
        text = texts[number - 1]
        if part.cut_y is not None:
            if not 0 < part.cut_y <= height:
                raise invalid(f"Phần {number}: cut_y phải lớn hơn phần trước và không quá {height} (chiều cao ảnh thẻ)")
            until = part.cut_y / height
        elif part.until is not None:
            if not (math.isfinite(part.until) and 0 < part.until <= 1):
                raise invalid(f"Phần {number}: chỗ cắt phải nằm trong thẻ")
            until = part.until
        elif number == len(body.parts):
            until = 1.0
        else:
            raise invalid(f"Phần {number}: thiếu cut_y (dòng ảnh nơi phần này kết thúc)")
        if until <= last:
            raise invalid(
                f"Phần {number}: cut_y phải lớn hơn phần trước và không quá {height} (chiều cao ảnh thẻ)"
                if part.cut_y is not None
                else f"Phần {number}: chỗ cắt phải thấp hơn phần trước"
            )
        # The words time the part (videos.reveal_steps); the text is kept for the studio to show the parts again.
        parts.append({"until": round(until, 4), "words": len(text.split()), "text": text})
        last = until
    parts[-1]["until"] = 1.0  # the whole card once the last part is in
    voice_text = " ".join(texts)
    if len(voice_text) > MAX_VOICE_LENGTH:
        raise invalid(f"Lời đọc của các phần dài quá {MAX_VOICE_LENGTH} ký tự")
    scene.reveal = {"parts": parts}
    if voice_text:
        scene.voice_text = voice_text
    return _saved(db, video)
