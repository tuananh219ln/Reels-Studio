"""A member's picture, and the one of their own Muse assistant: a small square JPEG kept in storage
(docs/decisions/2026-12-02-member-avatar.md)."""

import hashlib
import io
import secrets

from PIL import Image, ImageOps

from .errors import ApiError
from .models import User
from .storage import DirectoryStorage
from .uploads import UploadRejected, image_extension

MAX_BYTES = 5 * 1024 * 1024
SIZE = 256


def key_of(user: User, assistant: bool = False) -> str | None:
    return user.assistant_avatar_key if assistant else user.avatar_key


def url_for(user_id: int, key: str | None, assistant: bool = False) -> str | None:
    """Where the web reads the picture; the version changes with every new picture, so a cached copy never lingers."""
    if not key:
        return None
    path = f"/api/avatars/{user_id}" + ("/assistant" if assistant else "")
    return f"{path}?v={hashlib.sha256(key.encode()).hexdigest()[:8]}"


def url(user: User, assistant: bool = False) -> str | None:
    return url_for(user.id, key_of(user, assistant), assistant)


def save(storage: DirectoryStorage, user: User, data: bytes, assistant: bool = False) -> None:
    """Checks the picture (JPG, PNG or WebP, at most 5 MB), cuts the middle square and keeps it as a small JPEG. The
    caller commits."""
    if len(data) > MAX_BYTES:
        raise ApiError(400, "avatar_too_large", "Ảnh đại diện tối đa 5 MB")
    try:
        image_extension(data)  # decodes it fully and refuses a bomb or anything but JPG, PNG, WebP
    except UploadRejected as err:
        raise ApiError(400, "avatar_invalid", str(err)) from None
    with Image.open(io.BytesIO(data)) as source:
        picture = ImageOps.exif_transpose(source).convert("RGB")
    square = ImageOps.fit(picture, (SIZE, SIZE))
    out = io.BytesIO()
    square.save(out, "JPEG", quality=88)
    key = f"avatars/{user.id}-{'assistant-' if assistant else ''}{secrets.token_hex(4)}.jpg"
    storage.save_bytes(key, out.getvalue())
    storage.delete(key_of(user, assistant))
    set_key(user, key, assistant)


def set_key(user: User, key: str | None, assistant: bool) -> None:
    if assistant:
        user.assistant_avatar_key = key
    else:
        user.avatar_key = key


def clear(storage: DirectoryStorage, user: User, assistant: bool = False) -> None:
    storage.delete(key_of(user, assistant))
    set_key(user, None, assistant)
