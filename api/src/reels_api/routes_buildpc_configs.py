"""The "Cấu hình" of the Build PC series (buildpc_config.py): one PC of eight parts, a product of the Shopee stock for
each, one episode a day. Any member sees them all; only the member who made one changes or deletes it."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from . import affiliate, buildpc_compat, buildpc_config
from .db import get_db
from .errors import ApiError
from .models import AffiliateProduct, BuildpcConfig, BuildpcSlot, KnowledgeTopic, Session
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


class ManualProduct(BaseModel):
    name: str
    price: int
    url: str = ""  # the member's own affiliate link; the pinned comment says "Săn tại đây: <link>"


class SlotPatch(BaseModel):
    product_id: int | None = None
    manual: ManualProduct | None = None  # a product typed in (its price is the deal price); null clears it
    reference_price: int | None = None
    variant: str | None = None


def _slot(config: BuildpcConfig, position: int) -> BuildpcSlot:
    slot = next((s for s in config.slots if s.position == position), None)
    if slot is None:
        raise ApiError(404, "slot_not_found", "Không tìm thấy ô của cấu hình")
    return slot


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
    slot = _slot(config, position)
    buildpc_config.set_slot(db, config, slot, body.model_dump(exclude_unset=True))
    db.commit()
    return buildpc_config.payload(config, me.user_id)


@router.get("/{config_id}/compat")
def compat(
    config_id: int,
    product_id: int | None = None,
    position: int | None = None,
    variant: str | None = None,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
) -> dict:
    """Without `product_id`: every chosen part against the others. With it: what that product gives for the part at
    `position` (by default the part its specs say it is, else the next one without a video)."""
    config = _config(db, config_id)
    if product_id is None:
        return {"slots": buildpc_compat.whole(config)}
    product = db.get(AffiliateProduct, product_id)
    if product is None:
        raise ApiError(404, "product_not_found", "Không tìm thấy sản phẩm (có thể đã bị xóa)")
    if position is not None:
        slot = _slot(config, position)
    else:
        part = (product.specs or {}).get("part")
        slot = next(
            (s for s in config.slots if buildpc_compat.SPEC_PARTS[s.part] == part),
            next((s for s in config.slots if s.video_id is None), config.slots[-1]),
        )
    if variant is None and slot.product_id == product.id:
        variant = slot.variant
    result = buildpc_compat.for_product(config, slot, product, variant)
    return {"product_id": product.id, "position": slot.position, **result}


@router.get("/{config_id}/slots/{position}/candidates")
def candidates(
    config_id: int, position: int, me: Session = Depends(current_member), db: DbSession = Depends(get_db)
) -> list[dict]:
    """The group's usable Shopee products with how each would fit the part, best first."""
    config = _config(db, config_id)
    slot = _slot(config, position)
    products = db.scalars(
        select(AffiliateProduct).where(
            AffiliateProduct.knowledge_topic_id == config.knowledge_topic_id,
            AffiliateProduct.platform == "shopee",
            AffiliateProduct.status == "approved",
        )
    ).all()
    return buildpc_compat.ranked(config, slot, [p for p in products if affiliate.usable(p)])
