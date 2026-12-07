"""The "Thông số linh kiện" of a PC part sold in the stock (`affiliate_products.specs`,
docs/decisions/2026-12-07-product-specs.md), read from the product's own name.

`specs` holds only what is known, every field optional, with `source[field]` saying where it came from: "name" (read
here), "manual" (typed by a member) or "mcp" (written by a member's assistant). Reading the name again replaces the
"name" fields only. What the name does not say, or says two ways, stays empty: nothing is guessed. A product that is no
PC part has `{}`.

Migration 0162 calls `refreshed` to read the products already in the stock."""

import re

PARTS = ("cpu", "main", "ram", "ssd", "vga", "psu", "case", "cooler", "other")
SOCKETS = ("LGA1700", "LGA1851", "AM4", "AM5")
RAM_TYPES = ("DDR4", "DDR5")


def _re(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


# Chipset to socket. A letter may follow (B760M, X670E), a digit may not.
_CHIPSETS = {
    "LGA1700": "B760|H610|H770|Z790|B660|H670|Z690",
    "LGA1851": "B860|H810|Z890",
    "AM5": "A620|B650|X670|B840|B850|X870",
    "AM4": "A520|B450|B550|X570|A320",
}
_CHIPSET = _re(rf"(?<![A-Z0-9])({'|'.join(_CHIPSETS.values())})(?!\d)")

# Words that say what the thing is: the one that comes first in the name wins, so "Tản nhiệt CPU" is a cooler and
# "Mainboard ... khe RAM" a main board. A board is often named by its chipset alone.
_NOUNS = {
    "main": _re(rf"mainboard|bo mạch|{_CHIPSET.pattern}"),
    "cpu": _re(r"\bcpu\b|vi xử lý"),
    "ram": _re(r"\bram\b"),
    "ssd": _re(r"\bssd\b"),
    "vga": _re(r"card màn hình|card đồ họa|card đồ hoạ|\bvga\b"),
    "psu": _re(r"\bnguồn\b(?!\s*gốc)|\bpsu\b"),
    "case": _re(r"\bcase\b|vỏ máy"),
    "cooler": _re(r"tản nhiệt|tản khí|tản nước|\baio\b"),
}
# Model names, read only when no noun is there.
_MODELS = {
    "cpu": _re(r"\bcore i|\bryzen\b|\bcore ultra\b"),
    "vga": _re(r"\brtx|\bgtx|radeon rx"),
    "ssd": _re(r"\bnvme\b|\bm\.2\b"),
}
# A memory kit named without the word "RAM": its type and a size ("Trident Z5 DDR5-6000 32GB").
_KIT = (_re(r"(?<!G)DDR[45]"), _re(r"\d\s?GB\b|\bDDR[45][- ]?\d{4}"))

_CPU_SOCKETS = (
    ("LGA1700", _re(r"\bi[3579][- ]?1[234]\d{3}")),
    ("LGA1851", _re(r"\bcore ultra [579] 2\d{2}")),
    ("AM4", _re(r"\bryzen [3579] 5\d{3}")),
    ("AM5", _re(r"\bryzen [3579] [789]\d{3}")),
)
_DDR = {"DDR5": _re(r"(?<!G)DDR5|\bD5\b"), "DDR4": _re(r"(?<!G)DDR4|\bD4\b")}
_WATTS = _re(r"(?<!\d)(\d{3,4})\s?W\b")
_KIT_STICKS = _re(r"(?<![\d.])(\d)\s?x\s?\d{1,2}\s?GB")
_KIT_SIZE = _re(r"(?<![\d.])\d\s?x\s?\d{1,3}\s?GB")
_SIZE = _re(r"(?<![\d.])(\d{1,4})\s?(GB|TB)\b")
# Model numbers of processors ("12400F", "5700X3D"), not a socket's number or a clock.
_CPU_MODEL = _re(r"(?<![\d.])(?!1700\b|1851\b|1200\b)(\d{4,5}(?:KF|KS|K|F|X3D|XT|X|GT|G)?)\b(?!\s?[MG]Hz)")
_GPU_MODEL = _re(r"\b(?:RTX|GTX|RX)\s?(\d{4})(\s?(?:Ti|XTX|XT|Super))?")


def _one(values) -> str | None:
    """The single value found, None when there is none or they disagree."""
    found = set(values)
    return found.pop() if len(found) == 1 else None


def part_of(name: str) -> str | None:
    first = {part: match.start() for part, pattern in _NOUNS.items() if (match := pattern.search(name))}
    part = min(first, key=first.get) if first else None
    if part in (None, "cooler") and all(pattern.search(name) for pattern in _KIT):
        return "ram"  # "... DDR5 32GB, có tản nhiệt"
    if part is None:
        models = {key: match.start() for key, pattern in _MODELS.items() if (match := pattern.search(name))}
        part = min(models, key=models.get) if models else None
    return part


def _socket(part: str, name: str):
    named = [key for key in SOCKETS if re.search(rf"\b{key[:3]}\s?{key[3:]}\b", name, re.IGNORECASE)]
    if part == "cooler":
        # A cooler lists what it holds, often by the number alone: "hỗ trợ socket 1700/1851".
        named += [f"LGA{n}" for n in re.findall(r"(?<![\d.])(1700|1851)(?![\d.])", name)]
        return [key for key in SOCKETS if key in named] or None
    if named:
        return _one(named)
    if part == "main":
        return _one(
            socket
            for chipset in _CHIPSET.findall(name)
            for socket, listed in _CHIPSETS.items()
            if chipset.upper() in listed.split("|")
        )
    return _one(socket for socket, pattern in _CPU_SOCKETS if pattern.search(name))


def _board_size(name: str) -> str | None:
    if re.search(r"\bITX\b|mini-?ITX", name, re.IGNORECASE):
        return "ITX"
    if re.search(r"\bm-?ATX\b|\bmicro|\d{3}M\b", name, re.IGNORECASE):
        return "mATX"
    return "ATX" if re.search(r"\bATX\b", name, re.IGNORECASE) else None


def _case_boards(name: str) -> list[str] | None:
    small = r"\b(?:m|micro)[- ]?ATX\b"
    rest = re.sub(small, " ", name, flags=re.IGNORECASE)
    if re.search(r"(?<![A-Z])ATX\b", rest, re.IGNORECASE):
        return ["ATX", "mATX", "ITX"]
    if re.search(small, name, re.IGNORECASE):
        return ["mATX", "ITX"]
    return ["ITX"] if re.search(r"\bITX\b", name, re.IGNORECASE) else None


def _several_variants(part: str, name: str) -> bool:
    """Whether the one link sells different things ("12400F | 13400F", "650W | 750W", "8GB/16GB"): the stock's price may
    be another variant's than the one a video talks about."""
    if part == "cpu":
        found = {model.upper() for model in _CPU_MODEL.findall(name)}
    elif part == "main":
        found = {chipset.upper() for chipset in _CHIPSET.findall(name)}
    elif part == "psu":
        found = set(_WATTS.findall(name))
    elif part == "vga":
        found = {(number, suffix.strip().upper()) for number, suffix in _GPU_MODEL.findall(name)}
    elif part in ("ram", "ssd"):
        # "32GB (2x16GB)" is one kit; the sizes left after taking the kits out are the ones on sale.
        found = {(number, unit.upper()) for number, unit in _SIZE.findall(_KIT_SIZE.sub(" ", name))}
        if part == "ram" and all(pattern.search(name) for pattern in _DDR.values()):
            return True
    else:
        return False
    return len(found) > 1


def read(name: str, part: str | None = None) -> dict:
    """What a name says. `part` is given when somebody already said what the thing is."""
    part = part or part_of(name)
    if part is None:
        return {}
    found: dict = {"part": part}
    if part in ("cpu", "main", "cooler"):
        found["socket"] = _socket(part, name)
    if part in ("main", "ram"):
        found["ram_type"] = _one(key for key, pattern in _DDR.items() if pattern.search(name))
        if part == "main" and found["socket"] == "AM5" and not any(p.search(name) for p in _DDR.values()):
            found["ram_type"] = "DDR5"  # AM5 takes nothing else
    if part == "main":
        found["board_size"] = _board_size(name)
    if part == "case":
        found["case_boards"] = _case_boards(name)
    if part == "psu":
        watts = _one(_WATTS.findall(name))
        found["psu_watt"] = int(watts) if watts else None
    if part == "ram":
        sticks = _one(_KIT_STICKS.findall(name))
        found["ram_sticks"] = int(sticks) if sticks else None
    if _several_variants(part, name):
        found["variants_ambiguous"] = True
    return {key: value for key, value in found.items() if value is not None}


def refreshed(specs: dict | None, name: str) -> dict:
    """`specs` after the name is read again: what a member or an assistant wrote stays, the rest is the name's."""
    specs = specs or {}
    source = specs.get("source") or {}
    kept = {key: specs[key] for key, by in source.items() if by != "name" and key in specs}
    found = read(name, kept.get("part"))
    merged = {**found, **kept}
    if not merged:
        return {}
    merged["source"] = {key: source[key] if key in kept else "name" for key in merged}
    urls = {key: url for key, url in (specs.get("source_url") or {}).items() if key in kept}
    if urls:
        merged["source_url"] = urls
    return merged


# What a member or an assistant may write, and how each is checked.
LABELS = {
    "part": "Loại linh kiện",
    "socket": "Socket",
    "ram_type": "Loại RAM",
    "ram_slots": "Số khe RAM",
    "ram_sticks": "Số thanh RAM",
    "board_size": "Cỡ main",
    "case_boards": "Cỡ main case nhận",
    "gpu_length_mm": "Chiều dài VGA (mm)",
    "case_gpu_max_mm": "VGA dài tối đa (mm)",
    "cooler_height_mm": "Chiều cao tản (mm)",
    "case_cooler_max_mm": "Tản cao tối đa (mm)",
    "radiator_mm": "Radiator (mm)",
    "case_radiator_max_mm": "Radiator tối đa (mm)",
    "psu_watt": "Công suất nguồn (W)",
    "recommended_psu_w": "Nguồn khuyến nghị (W)",
    "tdp_w": "TDP (W)",
    "variants_ambiguous": "Link có nhiều phân loại",
}
BOARD_SIZES = ("ATX", "mATX", "ITX")
_CHOICES = {"part": PARTS, "ram_type": RAM_TYPES, "board_size": BOARD_SIZES}
_NUMBERS = {
    "ram_slots": (1, 8),
    "ram_sticks": (1, 8),
    "gpu_length_mm": (50, 600),
    "case_gpu_max_mm": (50, 600),
    "cooler_height_mm": (10, 250),
    "case_cooler_max_mm": (10, 250),
    "radiator_mm": (80, 480),
    "case_radiator_max_mm": (80, 480),
    "psu_watt": (100, 3000),
    "recommended_psu_w": (100, 3000),
    "tdp_w": (1, 1000),
}
# Measured numbers an assistant looks up: each needs the maker's page it was read from.
MEASURES = tuple(key for key in _NUMBERS if key.endswith(("_mm", "_w", "_watt")))


class SpecError(ValueError):
    """What is wrong, in words for the member."""


def _list(value, allowed, label: str) -> list[str]:
    if not isinstance(value, list) or not value or any(one not in allowed for one in value):
        raise SpecError(f"{label}: chọn trong {', '.join(allowed)}")
    return [one for one in allowed if one in value]


def checked(field: str, value, part: str | None):
    """A written value as it is kept. `part` says whether a socket is one (processor, board) or a list (cooler)."""
    label = LABELS.get(field)
    if label is None:
        raise SpecError(f"Không có thông số “{field}”")
    if field in _NUMBERS:
        low, high = _NUMBERS[field]
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
            raise SpecError(f"{label}: nhập số nguyên từ {low} đến {high}")
        return value
    if field == "variants_ambiguous":
        if not isinstance(value, bool):
            raise SpecError(f"{label}: chọn có hoặc không")
        return value
    if field == "case_boards":
        return _list(value, BOARD_SIZES, label)
    if field == "socket":
        if part == "cooler":
            return _list([value] if isinstance(value, str) else value, SOCKETS, label)
        value = value[0] if isinstance(value, list) and len(value) == 1 else value
        choices = SOCKETS
    else:
        choices = _CHOICES[field]
    if value not in choices:
        raise SpecError(f"{label}: chọn một trong {', '.join(choices)}")
    return value


def written(specs: dict | None, name: str, fields: dict, by: str, source_url: str | None = None) -> dict:
    """`specs` after `fields` are written by a member ("manual") or an assistant ("mcp"). None clears a field, and the
    name may fill it again."""
    specs = dict(specs or {})
    source = dict(specs.pop("source", {}))
    urls = dict(specs.pop("source_url", {}))
    part = fields.get("part") or specs.get("part") or part_of(name)
    for field, value in fields.items():
        urls.pop(field, None)
        if value is None:
            if field not in LABELS:
                raise SpecError(f"Không có thông số “{field}”")
            specs.pop(field, None)
            source.pop(field, None)
            continue
        specs[field] = checked(field, value, part)
        source[field] = by
        if source_url:
            urls[field] = source_url
    return refreshed({**specs, "source": source, "source_url": urls}, name)
