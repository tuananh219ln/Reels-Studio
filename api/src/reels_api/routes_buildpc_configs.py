"""The "Cấu hình" of the Build PC series (buildpc_config.py): one PC of eight parts, a product of the Shopee stock for
each, one episode a day. Any member sees them all; only the member who made one changes or deletes it."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from . import buildpc_config
from .db import get_db
from .errors import ApiError
from .models import BuildpcConfig, BuildpcSlot, KnowledgeTopic, Session
from .sessions import current_member

router = APIRouter(prefix="/api/buildpc-configs")


class ConfigBody(BaseModel):
    name: str
    knowledge_topic_id: int
    platform: str = ""
    purpose: str = ""
    budget: int


class ConfigPatch(BaseModel):
    name: str | None = None
    platform: str | None = None
    purpose: str | None = None
    budget: int | None = None


class SlotPatch(BaseModel):
    product_id: int | None = None
    reference_price: int | None = None


def _config(db: DbSession, config_id: int) -> BuildpcConfig:
    config = db.get(BuildpcConfig, config_id)
    if config is None:
        raise ApiError(404, "config_not_found", "Không tìm thấy cấu hình")
    return config


def _mine(config: BuildpcConfig, me: Session) -> None:
    if config.created_by_id != me.user_id:
        raise ApiError(403, "not_config_owner", "Chỉ người tạo cấu hình mới sửa được")


@router.get("")
def list_configs(me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> list[dict]:
    return buildpc_config.listing(db, me.user_id)


@router.post("", status_code=201)
def create_config(body: ConfigBody, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    if db.get(KnowledgeTopic, body.knowledge_topic_id) is None:
        raise buildpc_config.invalid("Hãy chọn nhóm chủ đề")
    config = buildpc_config.create(
        db, me.user_id, body.knowledge_topic_id, body.name, body.platform, body.purpose, body.budget
    )
    db.commit()
    return buildpc_config.payload(config, me.user_id)


@router.get("/{config_id}")
def get_config(config_id: int, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    return buildpc_config.payload(_config(db, config_id), me.user_id)


@router.patch("/{config_id}")
def patch_config(
    config_id: int, body: ConfigPatch, me: Session = Depends(current_member), db: DbSession = Depends(get_db)
) -> dict:
    config = _config(db, config_id)
    _mine(config, me)
    buildpc_config.update(config, body.model_dump(exclude_unset=True, exclude_none=True))
    db.commit()
    return buildpc_config.payload(config, me.user_id)


@router.delete("/{config_id}")
def delete_config(config_id: int, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    config = _config(db, config_id)
    _mine(config, me)
    db.delete(config)
    db.commit()
    return {"deleted": True}


@router.put("/{config_id}/slots/{position}")
def put_slot(
    config_id: int,
    position: int,
    body: SlotPatch,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
) -> dict:
    """Chooses the product and the reference price of a part: what the body names is set (a null product empties it)."""
    config = _config(db, config_id)
    _mine(config, me)
    slot: BuildpcSlot | None = next((s for s in config.slots if s.position == position), None)
    if slot is None:
        raise ApiError(404, "slot_not_found", "Không tìm thấy ô của cấu hình")
    buildpc_config.set_slot(db, config, slot, body.model_dump(exclude_unset=True))
    db.commit()
    return buildpc_config.payload(config, me.user_id)
