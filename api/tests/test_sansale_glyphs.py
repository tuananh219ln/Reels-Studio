"""The template's text uses only characters its fonts have (remotion/sansale/SPEC.md 9.1). The worker image has no font with
★ ✓ ▌ or emoji, so Chrome draws a square there; a symbol is drawn with SVG/CSS (src/Glyphs.tsx) instead."""

import re
import unicodedata
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "remotion" / "sansale" / "src"

# Latin (with Latin-1, Extended-A and B), Vietnamese (Latin Extended Additional, combining marks), the usual punctuation
# (dashes, quotes, bullet, ellipsis) and the đồng sign.
ALLOWED = (range(0x0000, 0x0250), range(0x0300, 0x0370), range(0x1E00, 0x1F00), range(0x2010, 0x2028), [0x20AB])


def allowed(char: str) -> bool:
    return any(ord(char) in group for group in ALLOWED)


def code_only(text: str) -> str:
    """The file without its comments (`//…` outside a string is enough here: no URL or `//` sits in a template string)."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    return "\n".join(re.sub(r"(?<!:)//.*$", "", line) for line in text.splitlines())


def strangers(text: str) -> list[str]:
    return sorted({f"U+{ord(c):04X} {unicodedata.name(c, '?')}" for c in code_only(text) if not allowed(c)})


def test_the_template_draws_no_character_outside_its_fonts():
    files = sorted(SRC.glob("*.tsx"))
    assert files, "remotion/sansale/src/*.tsx not found"
    found = {file.name: bad for file in files if (bad := strangers(file.read_text(encoding="utf-8")))}
    assert not found, f"characters the worker image cannot draw (use src/Glyphs.tsx or an SVG): {found}"


def test_the_scan_catches_a_star_a_tick_a_block_and_an_emoji_but_not_vietnamese():
    for bad in ("★", "✓", "▌", "🔥"):
        assert strangers(f"<div>{bad} GIÁ</div>"), bad
    assert strangers("<div>GIẢM 700K · 2.700.000đ – “ưu đãi”… ₫</div>") == []
    assert strangers("// ★ only in a comment\n/* ✓ */ <b>ok</b>") == []
