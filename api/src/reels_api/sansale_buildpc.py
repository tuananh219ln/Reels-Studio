"""A "Săn Sale Build PC" episode filled in from a part of a Cấu hình (docs/decisions/2026-12-05-sansale-buildpc-page.md):
its number, the part, the product's name and deal price, the reference price typed on the page, the parts hunted before
(`owned`) and a look that differs from the episode before. The hook, the specs and the captions are first drafts made
from the product's name and the two prices, for the member to edit on the video's page; an AI draft comes later."""

import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from . import sansale, sansale_intro, sansale_price
from .buildpc import spoken_price
from .buildpc_config import PARTS, label_of
from .errors import ApiError
from .models import BuildpcConfig, BuildpcSlot, Video

NAME_LENGTH = 200  # videos.name

# The template draws four pictures; any other part gets "none": a neutral frame with the part's name, never another part's picture.
ARTS = {"MAINBOARD": "main", "CPU": "cpu", "RAM": "ram", "SSD": "ssd"}
NO_ART = "none"
ALL_FX = {"rays": True, "sparks": True, "flare": True, "chroma": True}
LAST_NEXT = "TỔNG KẾT"
_MODEL = re.compile(r"[\w-]*\d[\w-]*")


def _cut(text: str, longest: int) -> str:
    """The text cut at a word, no longer than `longest`."""
    text = " ".join(text.split())
    if len(text) <= longest:
        return text
    return text[:longest].rsplit(" ", 1)[0] or text[:longest]


def _short(name: str) -> str:
    """The product's short name, shown in the progress board: its model (the first word with a digit), else its start."""
    model = _MODEL.search(name)
    return _cut(model.group(0) if model and len(model.group(0)) >= 3 else name, 24)


def _brand(name: str) -> str:
    """The product's name in capitals with its model starred (drawn in the second colour)."""
    brand = _cut(name.upper(), 60)
    return _MODEL.sub(
        lambda match: f"*{match.group(0)}*" if len(match.group(0)) >= 3 else match.group(0), brand, count=1
    )


def _dong(value: int) -> str:
    return f"{value:,}".replace(",", ".") + "Đ"


LONG_NAME = 40  # a product name longer than this, or with a "|", is not shown as it is: the member words it


def needs_display_name(name: str) -> bool:
    return "|" in name or len(name) > LONG_NAME


def name_prefix(config: BuildpcConfig) -> str:
    """The configuration in a few words, as the page's own picker names it: "Intel · Game · 30tr"."""
    millions = f"{config.budget / 1_000_000:.1f}".rstrip("0").rstrip(".").replace(".", ",")
    return " · ".join(part for part in (config.platform or config.name, config.purpose, f"{millions}tr") if part)


def internal_name(prefix: str, episode: dict) -> str:
    """ "Tên nội bộ" of a Build PC episode: "Intel · Game · 30tr · Tập 2/8 · CPU i5 14400F"."""
    label, short = label_of(episode["slot"]), episode.get("shortName") or ""
    part = short if short.casefold().startswith(label.casefold()) else f"{label} {short}".strip()
    return f"{prefix} · Tập {episode['tap']}/{len(PARTS)} · {part}"[:NAME_LENGTH]


def intro_variant(db: DbSession, config: BuildpcConfig) -> str:
    """The long intro for the group's first configuration (the series is new to its viewers), the short one after."""
    first = db.scalar(
        select(func.min(BuildpcConfig.id)).where(BuildpcConfig.knowledge_topic_id == config.knowledge_topic_id)
    )
    return "long" if config.id == first else "short"


def _chosen(slot: BuildpcSlot) -> tuple[str, int] | None:
    """The part's product as (name, deal price): the stock's, or the one typed in; None when it has none."""
    if slot.product is not None:
        return slot.product.name, slot.product.price
    if slot.manual_name is not None and slot.manual_price is not None:
        return slot.manual_name, slot.manual_price
    return None


def episode_for_slot(
    db: DbSession,
    slot: BuildpcSlot,
    look_number: int | None = None,
    display_name: str | None = None,
    different_look: bool = False,
) -> dict:
    """The episode data of a part, or an ApiError saying what the part lacks. `look_number` (1…10) is the member's own
    pick of a look; without it the look is the episode before's (a whole PC has one look), or, with `different_look`,
    one that differs from it."""
    product = slot.product  # None for a part whose product is typed in (`manual_name`)
    if product is None and slot.manual_name is None:
        raise ApiError(409, "slot_without_product", "Ô này chưa chọn hoặc nhập sản phẩm")
    name = product.name if product is not None else slot.manual_name
    deal = product.price if product is not None else slot.manual_price
    old = slot.reference_price
    if old is None:
        raise ApiError(409, "slot_without_reference", "Ô này chưa nhập giá tham khảo")
    if deal >= old:
        raise sansale.invalid("Giá deal phải thấp hơn giá tham khảo")
    config = slot.config
    label = label_of(slot.part)
    saved = old - deal
    made = [other for other in config.slots if other.position < slot.position and other.video_id is not None]
    owned = [
        {
            "slot": other.part,
            "name": _short(_chosen(other)[0]),
            "price": _chosen(other)[1],
            "saved": max(0, (other.reference_price or _chosen(other)[1]) - _chosen(other)[1]),
            "art": ARTS.get(other.part, NO_ART),
        }
        for other in made
        if _chosen(other) is not None
    ]
    before = db.get(Video, made[-1].video_id) if made else None
    previous = ((before.sansale or {}).get("episode") if before is not None else None) or None
    if look_number is None and previous is not None and not different_look:
        theme, variants, transition = sansale.same_look(previous)
    else:
        theme, variants, transition = sansale.look(look_number or sansale.pick_look(previous, slot.position))
    later = [part_label.upper() for _, part_label, _ in PARTS[slot.position :]]
    shown = " ".join((display_name or "").split())
    if needs_display_name(name) and not shown:
        raise sansale.invalid(
            "Tên sản phẩm có dấu | hoặc dài quá 40 ký tự, hãy nhập “Tên hiển thị trong video” "
            "(ghi rõ phiên bản ứng với giá deal)"
        )
    shown = shown or name
    short = _short(shown)
    first_episode = (
        {
            "intro": sansale_intro.new(intro_variant(db, config)),
            "voice": {"on": False, "lines": dict(sansale_intro.SPOKEN)},
        }
        if slot.position == 1
        else {}
    )
    return first_episode | {
        "tap": slot.position,
        "theme": theme,
        "variants": variants,
        "fx": {"transition": transition, **ALL_FX},
        "slot": slot.part,
        "art": ARTS.get(slot.part, NO_ART),
        "photo": product.id if product is not None and product.image_key else None,
        "hook": [_cut(label.upper(), 14), "GIẢM", sansale_price.hook_line("money", old, deal)],
        "brand": _brand(shown),
        "shortName": short,
        "callout": {
            "label": _cut(label.upper(), 24),
            "sub": _cut((config.platform or f"TẬP {slot.position}").upper(), 40),
        },
        "specs": [_cut(f"{label.upper()} {short.upper()}", 26), f"DEAL {_dong(deal)}", f"SÀN KHÁC {_dong(old)}"],
        **({"buy_link": slot.manual_url} if slot.manual_url else {}),
        "oldPrice": old,
        "dealPrice": deal,
        "stamp": "GIÁ SỐC",
        "owned": owned,
        "next": later[0] if later else LAST_NEXT,
        "poll": [*later, LAST_NEXT, LAST_NEXT][:2],
        "captions": [
            f"{label} mà giảm tận {saved // 1000} nghìn?" if saved >= 1000 else f"{label} giá tốt đây!",
            _cut(shown, 120),
            f"Sàn khác {spoken_price(old)}, deal này chỉ {spoken_price(deal)}",
            f"Mở khoá món thứ {slot.position}. Tập sau săn {later[0].title()}!"
            if later
            else "Đủ bộ rồi, cảm ơn đã xem!",
        ],
    }
