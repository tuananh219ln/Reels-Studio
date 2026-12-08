"""A "Cấu hình" of the Build PC series (docs/decisions/2026-12-04-buildpc-config.md): one PC of eight parts, one
episode a day, each part a product of the group's Shopee stock.

The order and the shares of the budget are the season plan of the series handbook (section 6): the main board
first and the case before the graphics card, so every later part can say "fits the part I already have"; the graphics
card takes the largest share, and a last share is kept as a reserve that belongs to no part."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import object_session

from . import affiliate, buildpc_compat, product_images
from .errors import ApiError
from .models import AffiliateProduct, BuildpcConfig, BuildpcSlot, Publication, Video

# (key, name shown, share of the budget in percent), in the order the episodes come. The keys are the ones the video's
# "parts" scene draws (buildpc_scenes.PARTS). 4% of the budget is a reserve: no part holds it.
PARTS: list[tuple[str, str, int]] = [
    ("MAINBOARD", "Mainboard", 10),
    ("CPU", "CPU", 16),
    ("RAM", "RAM", 11),
    ("SSD", "SSD", 7),
    ("CASE", "Case", 4),
    ("GPU", "VGA", 38),
    ("PSU", "Nguồn", 6),
    ("COOLER", "Tản nhiệt", 4),
]
TOTAL = len(PARTS)
MIN_BUDGET, MAX_BUDGET = 1_000_000, 1_000_000_000
MAX_PRICE = 1_000_000_000
ROUND = 10_000  # a part's planned amount is rounded to ten thousand


def invalid(message: str) -> ApiError:
    return ApiError(422, "invalid_config", message)


def _name(value, what: str, longest: int, required: bool = True) -> str:
    text = " ".join(str(value or "").split())
    if required and not text:
        raise invalid(f"Hãy nhập {what}")
    if len(text) > longest:
        raise invalid(f"{what[0].upper() + what[1:]} dài quá {longest} ký tự")
    return text


def _money(value, what: str, lowest: int, highest: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not lowest <= value <= highest:
        raise invalid(f"{what[0].upper() + what[1:]} phải là số đồng từ {lowest:,} đến {highest:,}".replace(",", "."))
    return value


def planned(budget: int, share: int) -> int:
    return round(budget * share / 100 / ROUND) * ROUND


def create(db: DbSession, user_id: int, topic_id: int, name, platform, purpose, budget) -> BuildpcConfig:
    """A configuration with its eight empty parts. The caller commits."""
    config = BuildpcConfig(
        name=_name(name, "tên cấu hình", 80),
        platform=_name(platform, "nền tảng", 80, required=False),
        purpose=_name(purpose, "nhu cầu chính", 80, required=False),
        budget=_money(budget, "ngân sách", MIN_BUDGET, MAX_BUDGET),
        knowledge_topic_id=topic_id,
        created_by_id=user_id,
    )
    config.slots = [
        BuildpcSlot(position=i, part=key, planned=planned(config.budget, share))
        for i, (key, _, share) in enumerate(PARTS, start=1)
    ]
    db.add(config)
    db.flush()
    return config


def update(config: BuildpcConfig, fields: dict) -> None:
    """Changes the fields that are given; a new budget plans every part again."""
    if "name" in fields:
        config.name = _name(fields["name"], "tên cấu hình", 80)
    if "platform" in fields:
        config.platform = _name(fields["platform"], "nền tảng", 80, required=False)
    if "purpose" in fields:
        config.purpose = _name(fields["purpose"], "nhu cầu chính", 80, required=False)
    if "budget" in fields:
        config.budget = _money(fields["budget"], "ngân sách", MIN_BUDGET, MAX_BUDGET)
        for slot, (_, _, share) in zip(config.slots, PARTS):
            slot.planned = planned(config.budget, share)


def set_slot(db: DbSession, config: BuildpcConfig, slot: BuildpcSlot, fields: dict) -> None:
    """Chooses the product and the reference price of a part. A product must be one the stock lets a video use
    (approved and still meeting the rules), on Shopee, in the configuration's group, and in no other part of it."""
    manual = fields.get("manual")
    if manual is not None:
        _set_manual(slot, manual)
    elif "manual" in fields:
        slot.manual_name = slot.manual_price = slot.manual_url = None
    if "product_id" in fields and manual is None:
        product_id = fields["product_id"]
        if product_id is None:
            # The relationship too, not only the id: sessions here do not expire on commit, so a product already loaded
            # (or loaded as none) would be read stale until the session is dropped.
            slot.product, slot.product_id, slot.variant = None, None, None
            slot.manual_name = slot.manual_price = slot.manual_url = None
        else:
            product = db.get(AffiliateProduct, product_id)
            if product is None:
                raise ApiError(404, "product_not_found", "Không tìm thấy sản phẩm (có thể đã bị xóa)")
            if product.knowledge_topic_id != config.knowledge_topic_id:
                raise ApiError(409, "product_other_group", "Sản phẩm không thuộc nhóm của cấu hình này")
            if product.platform != "shopee" or not affiliate.usable(product):
                raise ApiError(
                    409, "product_not_approved", "Chỉ chọn được sản phẩm Shopee đã duyệt và còn đạt tiêu chí"
                )
            if any(other.product_id == product.id and other.id != slot.id for other in config.slots):
                raise ApiError(409, "product_in_config", "Sản phẩm này đã nằm ở một ô khác của cấu hình")
            if product.id != slot.product_id:
                slot.variant = None  # it was the other product's
            slot.product, slot.product_id = product, product.id
            slot.manual_name = slot.manual_price = slot.manual_url = None  # a stock product replaces a typed one
    if "variant" in fields:
        slot.variant = _name(fields["variant"], "phân loại", 60, required=False) or None
    if "reference_price" in fields:
        price = fields["reference_price"]
        slot.reference_price = None if price is None else _money(price, "giá tham khảo", 1000, MAX_PRICE)


def _set_manual(slot: BuildpcSlot, manual: dict) -> None:
    """The part's product typed in: its name and its deal price. It takes the stock product's place (and the other way
    round), so a part has one or the other."""
    name = _name(manual.get("name"), "tên sản phẩm", 120)
    price = _money(manual.get("price"), "giá deal", 1000, MAX_PRICE)
    from .sansale import clean_link  # sansale imports models only, but not at the top: this module is read early

    slot.manual_name, slot.manual_price, slot.manual_url = name, price, clean_link(manual.get("url")) or None
    slot.product, slot.product_id, slot.variant = None, None, None


def has_product(slot: BuildpcSlot) -> bool:
    """The part has a product, from the stock or typed in."""
    return slot.product_id is not None or slot.manual_name is not None


def label_of(part: str) -> str:
    return next(label for key, label, _ in PARTS if key == part)


def _deal_price(video: Video | None) -> int | None:
    deal = (video.buildpc or {}).get("deal") if video is not None else None
    price = deal.get("price") if isinstance(deal, dict) else None
    return price if isinstance(price, int) and not isinstance(price, bool) else None


def episode_of(db: DbSession, slot: BuildpcSlot, episode: dict) -> dict:
    """The episode data a part makes: its number, its part and its place in the series come from the configuration,
    whatever the form sent; the rest (prices, features, ...) is the member's. The series carries the board of the whole
    PC (handbook section 5): each part with its deal price once hunted (this episode's own is the one typed on the form),
    the budget, and, for the last part, what the parts cost elsewhere, so the progress and the wrap-up scenes are drawn
    from the configuration and nothing is counted by hand."""
    config = slot.config
    labels = [label.upper() for _, label, _ in PARTS]
    typed = episode.get("deal")
    typed = typed.get("price") if isinstance(typed, dict) else None
    items = []
    for other in config.slots:
        if other.id == slot.id:
            price = typed if isinstance(typed, int) and not isinstance(typed, bool) else None
        else:
            price = _deal_price(db.get(Video, other.video_id)) if other.video_id is not None else None
        items.append({"label": label_of(other.part).upper(), "price": price})
    series = {
        "total": TOTAL,
        "done": slot.position - 1,
        "next": labels[slot.position : slot.position + 3],
        "items": items,
        "budget": config.budget,
    }
    references = [other.reference_price for other in config.slots]
    if slot.position == TOTAL and all(references):
        series["reference_total"] = sum(references)
    context = {"name": config.name, "platform": config.platform, "purpose": config.purpose}
    return {
        **episode,
        "episode": slot.position,
        "part": label_of(slot.part),
        "series": series,
        "context": {k: v for k, v in context.items() if v},
    }


def slot_for_episode(db: DbSession, slot_id: int) -> BuildpcSlot:
    """The part an episode is made for, or ApiError saying why it cannot be: it must exist, have a product, and have no
    episode yet (a part whose video was deleted may be made again)."""
    slot = db.get(BuildpcSlot, slot_id)
    if slot is None:
        raise ApiError(404, "slot_not_found", "Không tìm thấy ô của cấu hình")
    if not has_product(slot):
        raise ApiError(409, "slot_without_product", "Ô này chưa chọn hoặc nhập sản phẩm")
    if slot.product is not None and (slot.product.specs or {}).get("variants_ambiguous") and not slot.variant:
        raise ApiError(409, "slot_without_variant", "Link có nhiều phân loại, hãy ghi phân loại đã chọn")
    if slot.video_id is not None and db.get(Video, slot.video_id) is not None:
        raise ApiError(409, "slot_has_episode", "Ô này đã có tập, xoá video của nó trước nếu muốn làm lại")
    return slot


def video_tags(db: DbSession, video: Video) -> list[dict]:
    """What the list says of an episode, in order: where its file stands, then what needs a look before it is posted.
    Each is {id, text, warn}: `warn` is what the member should act on."""
    from . import sansale, sansale_voice  # sansale_voice reads videos.py, which reads this module

    tags = [{"id": "rendered", "text": "Đã render" if video.mp4_key else "Chưa render", "warn": not video.mp4_key}]
    state = video.sansale or {}
    episode = state.get("episode")
    if episode:
        rendered = state.get("rendered")
        if rendered is not None and sansale.is_outdated(
            episode, video.kind, rendered, sansale_voice.sound_state(video)
        ):
            tags.append({"id": "outdated", "text": "MP4 cũ", "warn": True})
        priced = episode.get("priced_at")
        if priced and datetime.now(UTC) - datetime.fromisoformat(priced) > sansale.PRICE_MAX_AGE:
            tags.append({"id": "price_old", "text": "Giá quá 24 giờ", "warn": True})
        if not (state.get("post_title") or "").strip():
            tags.append({"id": "no_title", "text": "Thiếu tiêu đề", "warn": True})
    posted = db.scalar(
        select(Publication.id)
        .where(Publication.video_id == video.id, Publication.status.in_(("published", "scheduled")))
        .limit(1)
    )
    if posted is not None:
        tags.append({"id": "posted", "text": "Đã đăng", "warn": False})
    return tags


def payload(config: BuildpcConfig, viewer_id: int) -> dict:
    from .routes_affiliate import _picture  # the stock's own picture address, as the product table shows it

    db = object_session(config)
    compat = {row.pop("position"): row for row in buildpc_compat.whole(config)}
    slots = []
    for slot in config.slots:
        product = slot.product
        video = db.get(Video, slot.video_id) if slot.video_id is not None else None
        slots.append(
            {
                "id": slot.id,
                "position": slot.position,
                "part": slot.part,
                "label": label_of(slot.part),
                "planned": slot.planned,
                "product": None
                if product is None
                else {
                    "id": product.id,
                    "name": product.name,
                    "price": product.price,
                    "image": _picture(product, str(product_images.SQUARES[0])),
                    "variants_ambiguous": bool((product.specs or {}).get("variants_ambiguous")),
                },
                "manual": None
                if slot.manual_name is None
                else {"name": slot.manual_name, "price": slot.manual_price, "url": slot.manual_url or ""},
                "variant": slot.variant,
                "compat": compat.get(slot.position),
                "reference_price": slot.reference_price,
                "video_id": slot.video_id,
                # What the list says of the episode: only where it stands as a file (posting is the video page's).
                "video_state": None if video is None else ("Đã render" if video.mp4_key else "Chưa render"),
                "video_tags": [] if video is None else video_tags(db, video),
                # The name the episode shows (its shortName), not the stock's long product name.
                "short_name": ((video.sansale or {}).get("episode") or {}).get("shortName") if video else None,
            }
        )
    return {
        "id": config.id,
        "name": config.name,
        "platform": config.platform,
        "purpose": config.purpose,
        "budget": config.budget,
        "knowledge_topic_id": config.knowledge_topic_id,
        "created_by_id": config.created_by_id,
        "can_edit": config.created_by_id == viewer_id,
        "slots": slots,
    }


def listing(db: DbSession, viewer_id: int) -> list[dict]:
    configs = db.scalars(select(BuildpcConfig).order_by(BuildpcConfig.id.desc())).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "platform": c.platform,
            "purpose": c.purpose,
            "budget": c.budget,
            "knowledge_topic_id": c.knowledge_topic_id,
            "can_edit": c.created_by_id == viewer_id,
            "chosen": sum(1 for s in c.slots if has_product(s)),
            "made": sum(1 for s in c.slots if s.video_id is not None),
            "total": TOTAL,
        }
        for c in configs
    ]
