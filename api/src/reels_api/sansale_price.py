"""The figures a Build PC episode's words repeat from its two prices (docs/decisions/2026-12-08-sansale-price-follow.md):
the hook's accent line (a percent or the money saved) and the prices, the saving and the percent in the captions and
the spoken lines. A new price or a new accent kind changes those figures and nothing else. No database."""

import re

from .buildpc import SPOKEN_DIGITS, spoken_price
from .sansale_shop import deal_words

MODES = ("money", "percent")
CHEAPER = "RẺ HƠN"  # the accent line when there is no figure worth saying


def percent(old: int, deal: int) -> int:
    """How much cheaper the deal is, in whole percent (0 when it is not cheaper)."""
    return round((old - deal) * 100 / old) if old > 0 and deal < old else 0


def hook_line(mode: str, old: int, deal: int) -> str:
    """The hook's accent line made again: "25%" or "920K"."""
    if mode == "percent":
        return f"{percent(old, deal)}%" if percent(old, deal) else CHEAPER
    saved = old - deal
    return f"{saved // 1000}K" if saved >= 1000 else CHEAPER


def mode_of(episode: dict) -> str:
    """The kind of accent line: the one a member chose, else the one the line already is (a "%" in it)."""
    chosen = episode.get("hook_mode")
    if chosen in MODES:
        return chosen
    hook = episode.get("hook") or []
    return "percent" if len(hook) > 2 and "%" in hook[2] else "money"


def say_percent(value: int) -> str:
    """A percent as the narrator says it: 25 -> "hai mươi lăm phần trăm", 100 -> "một trăm phần trăm"."""
    if value >= 100:
        return "một trăm phần trăm"
    tens, units = divmod(value, 10)
    words: list[str] = []
    if tens == 1:
        words.append("mười")
    elif tens:
        words.append(f"{SPOKEN_DIGITS[tens]} mươi")
    if units:
        words.append("lăm" if units == 5 and tens else "mốt" if units == 1 and tens > 1 else SPOKEN_DIGITS[units])
    return " ".join([*words, "phần trăm"]) if words else "không phần trăm"


def _dotted(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def _forms(old: int, new: int) -> dict[str, str]:
    """The ways a money figure is written or said, the old one (lower case) to the new one."""
    return {
        f"{_dotted(old)}đ": f"{_dotted(new)}đ",
        f"{_dotted(old)} đ": f"{_dotted(new)} đ",
        spoken_price(old).lower(): spoken_price(new),
        deal_words(old).lower(): deal_words(new),
    }


def swaps(old: tuple[int, int], new: tuple[int, int]) -> dict[str, str]:
    """Every figure that changed, as the words it appears in (lower case) to the words that replace it. `old` and `new`
    are (reference price, deal price)."""
    out: dict[str, str] = {}
    out.update(_forms(old[0], new[0]))
    out.update(_forms(old[1], new[1]))
    saved_old, saved_new = old[0] - old[1], new[0] - new[1]
    if saved_old >= 1000 and saved_new >= 1000:
        out.update(_forms(saved_old, saved_new))
        out[f"{saved_old // 1000}k"] = f"{saved_new // 1000}K"
        out[f"{saved_old // 1000} nghìn"] = f"{saved_new // 1000} nghìn"
    pct_old, pct_new = percent(*old), percent(*new)
    if pct_old and pct_new:
        out[f"{pct_old}%"] = f"{pct_new}%"
        out[say_percent(pct_old)] = say_percent(pct_new)
    return {k: v for k, v in out.items() if k != v.lower() and k}


def _replace(text: str, table: dict[str, str], pattern: re.Pattern) -> str:
    def swap(match: re.Match) -> str:
        new = table[match.group(0).lower()]
        return new.upper() if match.group(0).isupper() else new  # "DEAL 2.760.000Đ" stays in capitals

    return pattern.sub(swap, text)


def _pattern(table: dict[str, str]) -> re.Pattern:
    alternatives = "|".join(re.escape(key) for key in sorted(table, key=len, reverse=True))
    return re.compile(rf"(?<![\w.,])(?:{alternatives})(?!\w)", re.IGNORECASE)


def follow(before: dict, episode: dict, patch: dict, kind: str) -> dict:
    """`episode` (checked, the member's change in) with the hook's accent line and the figures in the words made again
    when the prices or the kind of accent line changed. The accent line itself is made again when it is still what the
    old prices made (or the member just chose its kind); a figure inside a longer text is swapped for the new one, and
    a text without the old figure is left as it is. A change of the lines themselves in the same request wins."""
    if kind not in ("sansale-buildpc", "sansale-review"):
        return episode
    old = (before["oldPrice"], before["dealPrice"])
    new = (episode["oldPrice"], episode["dealPrice"])
    old_mode, mode = mode_of(before), mode_of(episode)
    if old == new and old_mode == mode:
        return episode
    made = dict(episode)
    made["hook_mode"] = mode
    hook = list(episode["hook"])
    table = swaps(old, new) if old != new else {}
    if table:
        pattern = _pattern(table)
        hook = [_replace(line, table, pattern) for line in hook]
        made["specs"] = [_replace(line, table, pattern) for line in episode["specs"]]
        made["captions"] = [_replace(line, table, pattern) for line in episode["captions"]]
        if voice := episode.get("voice"):
            lines = {key: _replace(text, table, pattern) for key, text in (voice.get("lines") or {}).items()}
            made["voice"] = {**voice, "lines": lines}
    typed = "hook" in patch
    if not typed and (mode != old_mode or hook[2] == hook_line(old_mode, *old) or hook[2].strip() == ""):
        hook[2] = hook_line(mode, *new)
    made["hook"] = hook
    return made


def stale(episode: dict) -> list[str]:
    """The places that still say a percent (or, in the accent line, a "K" figure) that is not the one the prices give: a
    text a member wrote by hand and then changed a price under. Only a warning: some of those are meant."""
    old, deal = episode["oldPrice"], episode["dealPrice"]
    pct = percent(old, deal)
    lines = {"sansale-hook-3": episode["hook"][2]}
    lines |= {f"sansale-caption-{n}": text for n, text in enumerate(episode["captions"], 1)}
    found = []
    for field, text in lines.items():
        figures = {int(m) for m in re.findall(r"(?<![\d.,])(\d+)\s*%", text)}
        if figures and figures != {pct}:
            found.append(field)
    saved = [int(m) for m in re.findall(r"(?<![\d.,])(\d+)K", episode["hook"][2], re.IGNORECASE)]
    if saved and saved != [(old - deal) // 1000] and "sansale-hook-3" not in found:
        found.append("sansale-hook-3")
    return found
