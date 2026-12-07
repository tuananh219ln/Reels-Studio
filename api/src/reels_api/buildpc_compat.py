"""Whether the parts of a Build PC configuration fit each other and their budget
(docs/decisions/2026-12-07-buildpc-compat.md).

The rules warn, they never block: a spec read from a name can be wrong or missing. Each answers `ok`, `warn` or
`unknown` (one side does not say: never shown as fitting). A product is checked against every other part of the
configuration that has a product, whichever was chosen first, so each rule reads the pair both ways."""

import re
from dataclasses import dataclass

from sqlalchemy import select

from . import product_specs
from .models import AffiliateProduct, BuildpcConfig, BuildpcSlot

# A slot's part (buildpc_config.PARTS) as the specs name it.
SPEC_PARTS = {
    "MAINBOARD": "main",
    "CPU": "cpu",
    "RAM": "ram",
    "SSD": "ssd",
    "CASE": "case",
    "GPU": "vga",
    "PSU": "psu",
    "COOLER": "cooler",
}
# Processors that came after their board's chipset (it may need a newer BIOS first): the model, then the chipsets.
_BIOS = (
    (r"ryzen [3579] 9\d{3}", r"A620|B650|X670"),
    (r"\bi[3579][- ]?14\d{3}|^\s*14\d{3}[A-Z]{0,2}\s*$", r"H610|B660|H670|Z690"),  # a variant may be "14400F" alone
)


@dataclass
class Item:
    """A product as one part of the PC: `variant` is the one chosen where the link sells several."""

    position: int
    part: str  # a key of SPEC_PARTS' values
    name: str
    price: int
    planned: int
    specs: dict
    variant: str


def item(slot: BuildpcSlot, product: AffiliateProduct, variant: str | None = None) -> Item:
    part = SPEC_PARTS[slot.part]
    specs = dict(product.specs or {})
    if specs.get("part") != part:
        # Chosen for this part, so its name is read as one; what somebody typed stays.
        source = specs.get("source") or {}
        typed = {key: specs[key] for key, by in source.items() if by != "name" and key in specs}
        specs = {**product_specs.read(product.name, part), **typed}
    variant = (variant or "").strip()
    if variant:
        specs.update({k: v for k, v in product_specs.read(variant, part).items() if k != "variants_ambiguous"})
    return Item(slot.position, part, product.name, product.price, slot.planned, specs, variant)


def _result(code: str, status: str, message: str, other: Item | None = None) -> dict:
    return {"code": code, "status": status, "message": message, "with_position": other.position if other else None}


def _at(one: Item, candidate: Item) -> str:
    """ " (tập n)" after the part that is not the one being looked at."""
    return "" if one is candidate else f" (tập {one.position})"


def _socket(cpu: Item, main: Item, me: Item) -> dict:
    other = main if me is cpu else cpu
    a, b = cpu.specs.get("socket"), main.specs.get("socket")
    if not a or not b:
        return _result("socket", "unknown", f"Chưa đủ thông số để kiểm socket với tập {other.position}.", other)
    if a != b:
        text = f"CPU socket {a}{_at(cpu, me)} không lắp được main {b}{_at(main, me)}."
        return _result("socket", "warn", text, other)
    return _result("socket", "ok", f"CPU và main cùng socket {a} (tập {other.position}).", other)


def _ram_type(ram: Item, main: Item, me: Item) -> dict:
    other = main if me is ram else ram
    a, b = ram.specs.get("ram_type"), main.specs.get("ram_type")
    if not a or not b:
        return _result("ram_type", "unknown", f"Chưa đủ thông số để kiểm loại RAM với tập {other.position}.", other)
    if a != b:
        text = f"RAM {a}{_at(ram, me)} không lắp được main {b}{_at(main, me)}."
        return _result("ram_type", "warn", text, other)
    return _result("ram_type", "ok", f"Cùng {a} với {'main' if me is ram else 'RAM'} tập {other.position}.", other)


def _cooler_socket(cooler: Item, held: Item, me: Item) -> dict:
    """`held` is the processor, or the board when no processor is chosen yet."""
    other = held if me is cooler else cooler
    holds, socket = cooler.specs.get("socket"), held.specs.get("socket")
    if not holds or not socket:
        text = f"Chưa đủ thông số để kiểm tản với tập {other.position}."
        return _result("cooler_socket", "unknown", text, other)
    holds = [holds] if isinstance(holds, str) else holds
    if socket not in holds:
        return _result("cooler_socket", "warn", f"Tản{_at(cooler, me)} không ghi hỗ trợ {socket}.", other)
    return _result("cooler_socket", "ok", f"Tản ghi hỗ trợ {socket} (tập {other.position}).", other)


def _bios(cpu: Item, main: Item, me: Item) -> dict | None:
    chip = cpu.variant or cpu.name
    board = f"{main.variant} {main.name}"
    for model, chipsets in _BIOS:
        if re.search(model, chip, re.I) and re.search(rf"(?<![A-Z0-9])({chipsets})(?!\d)", board, re.I):
            text = "CPU đời mới có thể cần cập nhật BIOS cho main này."
            return _result("bios", "warn", text, main if me is cpu else cpu)
    return None


def _fits(
    code: str, needs: Item, needs_key: str, case: Item, room_key: str, me: Item, what: str, spare: int = 0
) -> dict:
    """A part's size against what the case takes, in mm; a warning too when less than `spare` is left."""
    other = case if me is needs else needs
    size, room = needs.specs.get(needs_key), case.specs.get(room_key)
    if size is None or room is None:
        return _result(code, "unknown", f"Chưa đủ số đo để kiểm {what} với tập {other.position}.", other)
    fits = f"{what} {size} mm{_at(needs, me)}, case nhận tối đa {room} mm{_at(case, me)}"
    if size > room:
        return _result(code, "warn", f"Không vừa case: {fits}.", other)
    if room - size < spare:
        return _result(code, "warn", f"Chỉ dư {room - size} mm: {fits}.", other)
    return _result(code, "ok", f"Vừa case: {fits}.", other)


def _board_case(main: Item, case: Item, me: Item) -> dict:
    other = case if me is main else main
    size, takes = main.specs.get("board_size"), case.specs.get("case_boards")
    if not size or not takes:
        return _result("board_case", "unknown", f"Chưa đủ thông số để kiểm cỡ main với tập {other.position}.", other)
    if size not in takes:
        text = f"Main {size}{_at(main, me)} không lắp được case{_at(case, me)} (nhận {', '.join(takes)})."
        return _result("board_case", "warn", text, other)
    return _result("board_case", "ok", f"Case nhận main {size} (tập {other.position}).", other)


def _is_water(cooler: Item) -> bool:
    if cooler.specs.get("radiator_mm"):
        return True
    return not cooler.specs.get("cooler_height_mm") and bool(re.search(r"tản nước|\baio\b", cooler.name, re.I))


def _psu(psu: Item, vga: Item, cpu: Item | None, me: Item) -> dict:
    """The maker's recommended supply for the card, and, where both draws are typed in, processor + card + 150 W. The
    card's draw is never estimated."""
    other = vga if me is psu else psu
    needed = [vga.specs.get("recommended_psu_w")]
    if cpu and cpu.specs.get("tdp_w") and vga.specs.get("tdp_w"):
        needed.append(cpu.specs["tdp_w"] + vga.specs["tdp_w"] + 150)
    needed = [watts for watts in needed if watts]
    watts = psu.specs.get("psu_watt")
    if not watts or not needed:
        return _result("psu_watt", "unknown", f"Chưa đủ số W để kiểm nguồn với tập {other.position}.", other)
    if watts < max(needed):
        text = f"Nguồn {watts} W{_at(psu, me)} yếu hơn mức cần {max(needed)} W cho bộ này."
        return _result("psu_watt", "warn", text, other)
    return _result("psu_watt", "ok", f"Nguồn {watts} W đủ mức cần {max(needed)} W (tập {other.position}).", other)


def _ram_slots(ram: Item, main: Item, me: Item) -> dict | None:
    """Every board has two slots, so a kit of two is no question when the board's count is not known."""
    sticks, slots = ram.specs.get("ram_sticks"), main.specs.get("ram_slots")
    other = main if me is ram else ram
    if not sticks or (not slots and sticks <= 2):
        return None
    if not slots:
        return _result("ram_slots", "unknown", f"Chưa biết số khe RAM của main tập {main.position}.", other)
    if sticks > slots:
        text = f"Kit {sticks} thanh{_at(ram, me)} nhiều hơn {slots} khe của main{_at(main, me)}."
        return _result("ram_slots", "warn", text, other)
    return _result("ram_slots", "ok", f"Đủ khe cho {sticks} thanh (tập {other.position}).", other)


def _money(value: int) -> str:
    return f"{value:,}đ".replace(",", ".")


def _budget(me: Item) -> dict:
    if me.price <= me.planned:
        return _result("budget", "ok", f"Trong ngân sách dự kiến {_money(me.planned)}.")
    over = (me.price - me.planned) * 100 // me.planned if me.planned else 100
    text = f"Vượt ngân sách dự kiến {_money(me.planned)}: {_money(me.price)} (vượt {over}%)."
    return _result("budget", "warn", text)


def status_of(rules: list[dict]) -> str:
    found = {rule["status"] for rule in rules}
    return "warn" if "warn" in found else "unknown" if "unknown" in found else "ok"


def check(me: Item, others: list[Item]) -> dict:
    """`me` against the other chosen parts: {status, rules}."""
    parts = {one.part: one for one in [*others, me]}
    main, cpu, ram, cooler, case, vga, psu = (
        parts.get(key) for key in ("main", "cpu", "ram", "cooler", "case", "vga", "psu")
    )
    rules = []
    if cpu and main and me in (cpu, main):
        rules.append(_socket(cpu, main, me))
        if bios := _bios(cpu, main, me):
            rules.append(bios)
    if ram and main and me in (ram, main):
        rules.append(_ram_type(ram, main, me))
        if slots := _ram_slots(ram, main, me):
            rules.append(slots)
    held = cpu or main
    if cooler and held and me in (cooler, held):
        rules.append(_cooler_socket(cooler, held, me))
    if main and case and me in (main, case):
        rules.append(_board_case(main, case, me))
    if vga and case and me in (vga, case):
        rules.append(_fits("gpu_length", vga, "gpu_length_mm", case, "case_gpu_max_mm", me, "VGA dài", spare=10))
    if cooler and case and me in (cooler, case):
        if _is_water(cooler):
            rules.append(_fits("radiator", cooler, "radiator_mm", case, "case_radiator_max_mm", me, "radiator"))
        else:
            rules.append(_fits("cooler_height", cooler, "cooler_height_mm", case, "case_cooler_max_mm", me, "tản cao"))
    if psu and vga and me in (psu, vga, cpu):
        rules.append(_psu(psu, vga, cpu, me))
    if me.specs.get("variants_ambiguous"):
        chosen = f"đúng phân loại {me.variant}" if me.variant else "đúng phân loại sẽ chọn"
        rules.append(_result("variant", "warn", f"Link có nhiều phân loại: kiểm tra giá {chosen} trên Shopee."))
    rules.append(_budget(me))
    return {"status": status_of(rules), "rules": rules}


def chosen(config: BuildpcConfig) -> list[Item]:
    """Every part of the configuration that has a product."""
    return [item(slot, slot.product, slot.variant) for slot in config.slots if slot.product is not None]


def for_product(
    config: BuildpcConfig, slot: BuildpcSlot, product: AffiliateProduct, variant: str | None = None
) -> dict:
    """What choosing `product` for `slot` would give."""
    others = [one for one in chosen(config) if one.position != slot.position]
    return check(item(slot, product, variant), others)


def warnings_for_video(db, video_id: int) -> list[dict]:
    """What the episode of this video says that does not go with the other parts: the pair rules' warnings only (price
    and variants are the configuration page's business)."""
    slot = db.scalars(select(BuildpcSlot).where(BuildpcSlot.video_id == video_id)).first()
    if slot is None or slot.product is None:
        return []
    result = for_product(slot.config, slot, slot.product, slot.variant)
    return [rule for rule in result["rules"] if rule["status"] == "warn" and rule["with_position"] is not None]


def whole(config: BuildpcConfig) -> list[dict]:
    items = chosen(config)
    return [{"position": one.position, **check(one, [o for o in items if o is not one])} for one in items]


def ranked(config: BuildpcConfig, slot: BuildpcSlot, products: list[AffiliateProduct]) -> list[dict]:
    """The products offered for a part, the ones that fit first, then the unsure, then the warned; in each, the price
    closest to the part's budget first."""
    others = [one for one in chosen(config) if one.position != slot.position]
    rows = []
    for product in products:
        me = item(slot, product)
        of_part = (product.specs or {}).get("part") == me.part
        rows.append({"product_id": product.id, "of_part": of_part, "price": product.price, **check(me, others)})
    order = {"ok": 0, "unknown": 1, "warn": 2}
    rows.sort(key=lambda row: (order[row["status"]], abs(row["price"] - slot.planned), row["product_id"]))
    return rows
