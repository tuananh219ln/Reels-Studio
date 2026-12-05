"""The team's "Hiệu ứng" styles: named sets of the video's colour look, brightness fix, normalize, grain and vignette
that every member picks from on the video's "Thiết lập" tab.

A video copies a style's values into its own options, so editing or deleting a style never changes how an existing
video renders, and the brightness measured for each scene is never stored in a style. Like the text box styles, the
list is one team setting (no table of its own).
"""

import secrets

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from reels_render.grade import COLOR_LOOKS, GRAIN_STRENGTH

from .db import get_db
from .errors import ApiError
from .models import AppSetting, Session
from .routes_videos import invalid
from .sessions import current_member

router = APIRouter(prefix="/api/settings/effect-presets")

KEY = "effect_presets"
MAX_NAME_LENGTH = 40
MAX_PRESETS = 40


class PresetBody(BaseModel):
    name: str
    color_look: str = "none"
    auto_brightness: bool = False
    normalize_scenes: bool = False
    grain: str = "off"
    vignette: bool = False


def _presets(db: DbSession) -> list[dict]:
    setting = db.get(AppSetting, KEY)
    value = setting.value if setting else None
    return [preset for preset in value if isinstance(preset, dict)] if isinstance(value, list) else []


def _save(db: DbSession, presets: list[dict], user_id: int) -> None:
    setting = db.get(AppSetting, KEY)
    if setting is None:
        db.add(AppSetting(key=KEY, value=presets, updated_by_id=user_id))
    else:
        setting.value, setting.updated_by_id = presets, user_id
    db.commit()


def _clean(body: PresetBody, others: list[dict], user_id: int) -> dict:
    name = body.name.strip()
    if not name:
        raise invalid("Cần đặt tên cho kiểu hiệu ứng")
    if len(name) > MAX_NAME_LENGTH:
        raise invalid(f"Tên kiểu tối đa {MAX_NAME_LENGTH} ký tự")
    if any(preset.get("name", "").casefold() == name.casefold() for preset in others):
        raise invalid(f"Đã có kiểu tên “{name}”")
    if body.color_look not in COLOR_LOOKS:
        raise invalid("Mẫu màu không hợp lệ")
    if body.grain not in GRAIN_STRENGTH:
        raise invalid("Mức hạt phim không hợp lệ")
    return {
        "name": name,
        "color_look": body.color_look,
        "auto_brightness": body.auto_brightness,
        "normalize_scenes": body.normalize_scenes,
        "grain": body.grain,
        "vignette": body.vignette,
        "created_by_id": user_id,
    }


def _not_found() -> ApiError:
    return ApiError(404, "effect_preset_not_found", "Không còn kiểu hiệu ứng này (có thể đã bị xoá)")


@router.get("")
def list_presets(me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> list[dict]:
    return _presets(db)


@router.post("")
def create_preset(body: PresetBody, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    presets = _presets(db)
    if len(presets) >= MAX_PRESETS:
        raise invalid(f"Tối đa {MAX_PRESETS} kiểu hiệu ứng; xoá bớt kiểu không dùng")
    preset = {"id": secrets.token_hex(4)} | _clean(body, presets, me.user_id)
    _save(db, [*presets, preset], me.user_id)
    return preset


@router.delete("/{preset_id}")
def delete_preset(preset_id: str, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    presets = _presets(db)
    kept = [preset for preset in presets if preset.get("id") != preset_id]
    if len(kept) == len(presets):
        raise _not_found()
    _save(db, kept, me.user_id)
    return {"ok": True}
