"""The ten scenes of the "Săn Sale Build PC" video (buildpc.py holds the theme, the checks and the episode): one
function per scene writing its "Cảnh động" markup from the checked episode, the sounds each scene makes, and `build`,
the one door the rest of the app uses.

Every scene keeps its entrance at the theme's own speed and only its hold follows `seconds` (the narration). The
markup is deterministic (no clock, no random numbers): the same episode renders the same frames. The product photo, for
the scenes that show it, is assets/photo.jpg.
"""

import html as H
import json

from reels_render.sounds import SOUNDS

from . import buildpc
from .buildpc import SAFE_TOP, SIDE_MARGIN, WIDTH, fit_size, money, stage_anim, stage_layers, theme_css

WIDE = WIDTH - 2 * SIDE_MARGIN
PARTS = ("MAINBOARD", "CPU", "GPU", "RAM", "SSD", "PSU", "COOLER", "CASE")
MODES = ("SĂN SALE", "TÍCH GÓP", "TỰ RÁP")
NEEDS_PHOTO = ("product", "features", "fitfor")  # the scenes that show the product photo (assets/photo.jpg)


def _shell(sid: str, theme: dict, css: str, body: str, anim: list[str], seconds: float) -> str:
    """One scene's markup: its CSS (scoped to #bp<sid>), the background layers, its elements inside the camera that slowly
    pushes in, and its GSAP calls on the timeline `tl` (the scene's own, then the motion that never stops)."""
    scoped = css.replace("§", f"#bp{sid}")
    return (
        f"<style>{theme_css(theme)}{scoped}</style>"
        f'<div class="bp" id="bp{sid}">{stage_layers(sid)}<div class="cam">{body}</div></div>\n<script>\n'
        + "\n".join(anim).replace("§", f"#bp{sid}")
        + "\n"
        + "\n".join(stage_anim(sid, seconds))
        + "\n</script>"
    )


def _in(theme: dict) -> tuple[str, float, float]:
    motion = theme["motion"]
    return motion["in"]["ease"], motion["in"]["dur"], motion["stagger"]


def _js(text: str) -> str:
    """A string for a script: JSON, with "<" escaped so no text can close the script tag."""
    return json.dumps(text, ensure_ascii=False).replace("<", "\\u003c")


def _label(text: str, top: int, size: int = 28, extra: str = "") -> str:
    return (
        f'<div class="abs lbl" style="left:{SIDE_MARGIN}px;width:{WIDE}px;top:{top}px;text-align:center;'
        f'font-size:{size}px;{extra}">{H.escape(text)}</div>'
    )


def _big(text: str, top: int, biggest: int, color: str = "var(--text)", cls: str = "", glow: bool = False) -> str:
    size = fit_size(text, WIDE, biggest)
    shadow = "text-shadow:var(--glow);" if glow else "text-shadow:var(--dtext);"
    color = "var(--key)" if color == "var(--accent)" else color  # a marked word: the theme's key colour
    return (
        f'<div class="abs big {cls}" style="left:{SIDE_MARGIN}px;width:{WIDE}px;top:{top}px;text-align:center;'
        f'font-family:var(--display);font-weight:var(--dw);font-size:{size}px;line-height:1.1;color:{color};{shadow}">{H.escape(text)}</div>'
    )


def _chip(text: str, tone: str = "positive") -> str:
    return f'<span class="chip" style="color:var(--{tone});border-color:var(--{tone})">{H.escape(text)}</span>'


CHIP_CSS = (
    "§ .chips{display:flex;flex-wrap:wrap;gap:16px;justify-content:center}"
    "§ .chip{padding:14px 30px;border:2px solid;border-radius:40px;background:var(--card);font-weight:900;"
    "font-size:30px;white-space:nowrap}"
)


def _case(x: int, y: int, size: int, cls: str) -> str:
    """The wireframe PC case as an SVG whose strokes draw themselves (class `cls`'s paths)."""
    h = round(size * 1.6)
    return (
        f'<svg class="abs {cls}" style="left:{x}px;top:{y}px" width="{size}" height="{h}" viewBox="0 0 100 160" '
        'fill="none" stroke="var(--line)" stroke-width="2.5">'
        '<path class="st" d="M10 5 H90 V155 H10 Z"/><path class="st" d="M10 30 H90"/>'
        '<path class="st" d="M25 50 H75 V90 H25 Z"/><path class="st" d="M25 105 H50 V140 H25 Z"/>'
        '<path class="st" d="M60 105 H75 V140 H60 Z"/><circle class="st" cx="50" cy="18" r="6"/></svg>'
    )


DRAW = 'tl.fromTo("§ .st",{strokeDasharray:400,strokeDashoffset:400},{strokeDashoffset:0,duration:.6,stagger:.05,ease:"power2.out"},0);'


# --- 1: intro ---


def intro(ep: dict, theme: dict, seconds: float) -> str:
    ease, dur, stagger = _in(theme)
    body = (
        _case(WIDTH // 2 - 160, SAFE_TOP + 40, 320, "case")
        + _big("BUILD PC", SAFE_TOP + 640, 130, cls="t1")
        + _big("THEO KIỂU SĂN SALE", SAFE_TOP + 800, 70, "var(--accent)", "t2")
    )
    anim = [
        DRAW,
        f'tl.fromTo("§ .case",{{scale:.9}},{{scale:1.04,duration:{max(seconds, 1)},ease:"none"}},0);',
        f'tl.from("§ .t1",{{y:50,opacity:0,duration:{dur},ease:"{ease}"}},0.5);',
        f'tl.from("§ .t2",{{y:50,opacity:0,duration:{dur},ease:"{ease}"}},0.5+{stagger * 2});',
    ]
    return _shell("intro", theme, "§ .case{transform-origin:50% 50%}", body, anim, seconds)


# --- 2: question ---


def question(ep: dict, theme: dict, seconds: float) -> str:
    ease, dur, _ = _in(theme)
    cart = (
        f'<svg class="abs cart" style="left:640px;top:{SAFE_TOP + 120}px" width="320" height="320" viewBox="0 0 64 64" '
        'fill="none" stroke="var(--positive)" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M6 10 H14 L20 40 H50 L56 18 H16"/><circle cx="24" cy="50" r="4"/><circle cx="46" cy="50" r="4"/></svg>'
    )
    strike_y = SAFE_TOP + 740
    body = (
        _case(110, SAFE_TOP + 90, 200, "case")
        + cart
        + _big("MUA CẢ BỘ?", SAFE_TOP + 560, 130, cls="q")
        + f'<div class="abs strike" style="left:{SIDE_MARGIN}px;width:{WIDE}px;top:{strike_y}px;height:6px;'
        'background:var(--accent);transform-origin:0 50%;transform:rotate(-3deg)"></div>'
    )
    anim = [
        DRAW,
        f'tl.from("§ .cart",{{scale:0,duration:{dur},ease:"back.out(1.6)",transformOrigin:"50% 50%"}},.3);',
        f'tl.from("§ .q",{{y:40,opacity:0,duration:{dur},ease:"{ease}"}},.5);',
        'tl.fromTo("§ .strike",{scaleX:0},{scaleX:1,duration:.3,ease:"power2.out"},1.0);',
    ]
    return _shell("question", theme, "", body, anim, seconds)


# --- The board's tiles: parts as line icons, locked until hunted ---

ICONS = {  # 24x24 line icons of the eight parts, drawn in the text colour
    "MAINBOARD": '<rect x="3" y="3" width="18" height="18" rx="2"/><rect x="7" y="7" width="5" height="5"/><path d="M15 7h3M15 11h3M7 16h10"/>',
    "CPU": '<rect x="6" y="6" width="12" height="12" rx="1"/><rect x="9.5" y="9.5" width="5" height="5"/>'
    '<path d="M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3"/>',
    "GPU": '<rect x="2" y="7" width="20" height="10" rx="1.5"/><circle cx="9" cy="12" r="2.8"/><circle cx="16" cy="12" r="2.8"/><path d="M5 17v2"/>',
    "RAM": '<rect x="2" y="8" width="20" height="8" rx="1"/><path d="M5 11v2M9 11v2M13 11v2M17 11v2M5 16v2M19 16v2"/>',
    "SSD": '<rect x="3" y="8" width="18" height="8" rx="1.5"/><circle cx="7" cy="12" r="1"/><path d="M11 12h7"/>',
    "PSU": '<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="12" cy="12" r="4"/><path d="M12 10v4M10 12h4"/>',
    "COOLER": '<circle cx="12" cy="12" r="9"/><path d="M12 12c0-4 1-6 3-7M12 12c3 3 3 5 2 7M12 12c-4 0-6-1-7-3"/><circle cx="12" cy="12" r="1.4"/>',
    "CASE": '<rect x="6" y="2.5" width="12" height="19" rx="1.5"/><circle cx="12" cy="8" r="2"/><path d="M9 14h6M9 17h6"/>',
}
ICON_OF = {"VGA": "GPU", "NGUỒN": "PSU", "TẢN NHIỆT": "COOLER"}  # the board's names for the scene's
GENERIC_ICON = '<rect x="4" y="4" width="16" height="16" rx="3"/>'
LOCK = '<svg class="lock" viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>'
PULSE_REPEATS = 9  # the lit tile's border blinks every 1.2 s: 9 half-cycles of .6 s and back


def _tile(
    cls: str,
    label: str,
    sub: str = "",
    *,
    dim: bool = False,
    locked: bool = False,
    sale: bool = False,
    lit: bool = False,
) -> str:
    """One part of the board: its icon, name and an optional line under it; a padlock while it is not hunted, a SALE flag once it
    is, a blinking border on the part this episode hunts; `dim` fades a part that is not hunted yet. `cls` is the tile's whole
    class attribute."""
    name = label.upper()
    paths = ICONS.get(ICON_OF.get(name, name), GENERIC_ICON)
    icon = f'<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="var(--text)" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{paths}</svg>'
    return (
        f'<div class="{cls}"{' style="opacity:.4"' if dim else ""}>{icon}<span class="tx"><span class="nm">{H.escape(label)}</span>{sub}</span>'
        + (LOCK if locked else "")
        + ('<b class="sale">SALE</b>' if sale else "")
        + ('<i class="pulse"></i>' if lit else "")
        + "</div>"
    )


TILE_CSS = (
    "§ .cell,§ .card{height:130px;display:flex;align-items:center;gap:20px;padding:0 26px;position:relative;box-sizing:border-box;"
    "background:var(--card);color:var(--text);border:2px solid var(--cardBorder);border-radius:20px}"
    "§ .tx{display:flex;flex-direction:column;gap:6px;min-width:0}"
    "§ .nm{font-weight:900;font-size:32px}§ .cp{font-weight:600;font-size:24px;color:var(--textDim)}"
    "§ .ic{width:48px;height:48px;flex:none}"
    "§ .lock{position:absolute;right:16px;top:14px;width:24px;height:24px;fill:none;stroke:var(--textDim);stroke-width:2}"
    "§ .sale{position:absolute;right:14px;top:-14px;padding:2px 14px;border-radius:6px;background:var(--accent);color:var(--bg);"
    "font-weight:900;font-size:22px;letter-spacing:.08em}"
    "§ .pulse{position:absolute;left:-2px;top:-2px;right:-2px;bottom:-2px;border:2px solid var(--accent);border-radius:20px}"
    "§ .cell.now,§ .card.now{border-color:var(--accent);color:var(--accent)}"
)


def _pulse(sel: str) -> str:
    return f'tl.fromTo("§ {sel} .pulse",{{opacity:1}},{{opacity:.25,duration:.6,ease:"sine.inOut",repeat:{PULSE_REPEATS},yoyo:true}},.6);'


# --- 3: parts (a series) ---


def parts(ep: dict, theme: dict, seconds: float) -> str:
    ease, dur, stagger = _in(theme)
    series = ep["series"]
    total = series["total"]
    if "items" in series:  # the configuration's own parts, in its order; the one this episode hunts is lit
        names = [cell["label"] for cell in series["items"]]
        now = series["done"]
    else:
        names = [PARTS[i] if i < len(PARTS) else f"LINH KIỆN {i + 1}" for i in range(total)]
        now = names.index(ep["part"]) if ep["part"] in names else -1
    hunted = [bool(cell["price"]) for cell in series["items"]] if "items" in series else [False] * total
    board = "items" in series  # only a board knows which parts are hunted: without one nothing is dimmed or locked
    cards = "".join(
        _tile(
            "card now" if i == now else "card",
            n,
            dim=board and not hunted[i] and i != now,
            locked=board and not hunted[i] and i != now,
            sale=hunted[i],
            lit=i == now,
        )
        for i, n in enumerate(names)
    )
    css = (
        f"§ .grid{{left:{SIDE_MARGIN}px;width:{WIDE}px;top:{SAFE_TOP + 120}px;display:grid;grid-template-columns:1fr 1fr;"
        "gap:24px}" + TILE_CSS + CHIP_CSS
    )
    body = (
        _label("DANH SÁCH LINH KIỆN", SAFE_TOP)
        + f'<div class="abs grid">{cards}</div>'
        + f'<div class="abs chips" style="left:{SIDE_MARGIN}px;width:{WIDE}px;top:{SAFE_TOP + 120 + ((total + 1) // 2) * 154 + 40}px">'
        + "".join(_chip(m, "accent") for m in MODES)
        + "</div>"
    )
    after = round(0.3 + total * stagger + dur, 2)
    anim = [
        f'tl.from("§ .card",{{scale:.9,opacity:0,stagger:{stagger},duration:{dur},ease:"{ease}"}},.3);',
        f'tl.from("§ .chip",{{y:30,opacity:0,stagger:{stagger * 2},duration:{dur},ease:"{ease}"}},{after});',
    ]
    if now >= 0:
        anim.append(_pulse(".card.now"))
    return _shell("parts", theme, css, body, anim, seconds)


# --- 4: title ---


def title(ep: dict, theme: dict, seconds: float) -> str:
    ease, dur, stagger = _in(theme)
    top, h = SAFE_TOP + 60, 760
    corners = "".join(
        f'<i class="abs c" style="{v}:-3px;{s}:-3px;border-{v}:6px solid var(--accent);border-{s}:6px solid var(--accent)"></i>'
        for v in ("top", "bottom")
        for s in ("left", "right")
    )
    css = (
        f"§ .frame{{left:{SIDE_MARGIN + 20}px;width:{WIDE - 40}px;top:{top}px;height:{h}px;"
        "border:2px solid var(--cardBorder)}"
        "§ .c{width:60px;height:60px}"
    )
    series = ep.get("series")
    bar = ""
    if series:
        pct = round(series["done"] / series["total"] * 100)
        bar = (
            _label(f"TIẾN ĐỘ BUILD PC {series['done']}/{series['total']}", top + h - 130, 26)
            + f'<div class="abs" style="left:{SIDE_MARGIN + 120}px;width:{WIDE - 240}px;top:{top + h - 70}px;height:4px;'
            f'background:var(--cardBorder)"><div class="fill" style="width:{pct}%;height:100%;background:var(--accent)"></div></div>'
        )
    body = (
        f'<div class="abs frame">{corners}</div>'
        + _big("SĂN SALE", top + 180, 150, "var(--accent)", "t1", glow=False)
        + _big("BUILD PC", top + 360, 150, cls="t2")
        + _label(f"EPISODE {ep['episode']:02d}", top + 520, 40)
        + bar
    )
    anim = [
        f'tl.from("§ .frame",{{scale:.85,opacity:0,duration:{dur},ease:"{ease}"}},0);',
        f'tl.from("§ .t1",{{x:-120,opacity:0,duration:{dur},ease:"{ease}"}},.3);',
        f'tl.from("§ .t2",{{x:120,opacity:0,duration:{dur},ease:"{ease}"}},{0.3 + stagger * 2});',
        f'tl.from("§ .lbl",{{opacity:0,duration:{dur}}},.8);',
    ]
    return _shell("title", theme, css, body, anim, seconds)


# --- 5: product ---


def _photo_css(top: int, w: int, h: int) -> str:
    return (
        f"§ .ph{{left:{(WIDTH - w) // 2}px;top:{top}px;width:{w}px;height:{h}px;"
        "background:url(assets/photo.jpg) center/contain no-repeat}"
    )


HOLO = 520  # the hologram base under the product: two rings in a 520 px square, tipped flat to a 520x90 ellipse
HOLO_CSS = (
    f"§ .holo{{left:{(WIDTH - HOLO) // 2}px;width:{HOLO}px;height:{HOLO}px;"
    "transform:perspective(900px) rotateX(80deg);filter:drop-shadow(0 0 14px var(--accent))}"
    "§ .holo i{position:absolute;border-radius:50%;border:2px solid var(--accent)}"
    "§ .holo .r1{left:0;top:0;right:0;bottom:0;border-style:dashed}"
    "§ .holo .r2{left:90px;top:90px;right:90px;bottom:90px;opacity:.6}"
    "§ .wm{left:0;width:1080px;text-align:center;font-family:var(--display);font-weight:var(--dw);color:var(--text);opacity:.06;white-space:nowrap}"
)
FLOAT = 6  # px the product floats up and down, every 3.5 seconds
TILT = 2.5  # degrees it sways, every 6 seconds


def _loop(seconds: float, start: float, half: float) -> int:
    """The repeats of a back-and-forth tween of `half` seconds each way that starts at `start`, so it ends with the scene."""
    return max(0, int((seconds - start) / half) - 1)


def product(ep: dict, theme: dict, seconds: float) -> str:
    ease, dur, stagger = _in(theme)
    p = ep["product"]
    top, height = SAFE_TOP + 60, 600
    brand = p["brand"].upper()
    body = (
        f'<div class="abs wm" style="top:{SAFE_TOP + 120}px;font-size:{fit_size(brand, 1000, 260)}px;line-height:1">{H.escape(brand)}</div>'
        f'<div class="abs holo" style="top:{top + height - 40 - HOLO // 2}px"><i class="r1"></i><i class="r2"></i></div>'
        '<div class="abs ph"></div>'
        + _label(f"{p['brand']}", SAFE_TOP + 700, 44)
        + _big(p["name"], SAFE_TOP + 780, 110, cls="nm")
        + (_label(p["variant"], SAFE_TOP + 930, 44) if p["variant"] else "")
    )
    anim = [
        f'tl.from("§ .ph",{{scale:.4,opacity:0,duration:{dur},ease:"back.out(1.4)",transformOrigin:"50% 50%"}},0);',
        f'tl.from("§ .holo i",{{scale:0,opacity:0,duration:{dur}}},.2);',  # the tilt stays on .holo, which no tween touches
        f'tl.from("§ .lbl,§ .nm",{{y:30,opacity:0,stagger:{stagger},duration:{dur},ease:"{ease}"}},.4);',
        # Always on: the rings turn against each other, the product floats and sways, the brand drifts behind it.
        f'tl.to("§ .holo .r1",{{rotation:{round(20 * seconds)},duration:{seconds:g},ease:"none"}},0);',
        f'tl.to("§ .holo .r2",{{rotation:-{round(20 * seconds)},duration:{seconds:g},ease:"none"}},0);',
        f'tl.to("§ .ph",{{y:-{FLOAT},duration:1.75,ease:"sine.inOut",repeat:{_loop(seconds, dur, 1.75)},yoyo:true}},{dur});',
        f'tl.to("§ .ph",{{rotation:{TILT},duration:1.5,ease:"sine.inOut"}},{dur});',
        f'tl.to("§ .ph",{{rotation:-{TILT},duration:3,ease:"sine.inOut",repeat:{_loop(seconds, dur + 1.5, 3)},yoyo:true}},{dur + 1.5});',
        f'tl.fromTo("§ .wm",{{x:-40}},{{x:40,duration:{seconds:g},ease:"none"}},0);',
    ]
    return _shell("product", theme, _photo_css(top, 640, height) + HOLO_CSS, body, anim, seconds)


# --- 6: refprice ---


PRICE_STEP = 190  # px between the reference-price cards


def refprice(ep: dict, theme: dict, seconds: float) -> str:
    """The reference prices stacked as cards that slide up one after another, then struck through by one accent line
    (the deal scene that follows counts the price down from them)."""
    ease, dur, stagger = _in(theme)
    prices = sorted(ep["reference_prices"])
    low, high = prices[0], prices[-1]
    first = SAFE_TOP + 200
    cards = "".join(
        f'<div class="abs pcard" style="top:{first + i * PRICE_STEP - 18}px"></div>' for i in range(len(prices))
    )
    rows = "".join(_big(money(v), first + i * PRICE_STEP, 120, cls="pr") for i, v in enumerate(prices))
    span = money(low) if low == high else f"{money(low)} – {money(high)}"
    middle = first + (len(prices) * PRICE_STEP - 40) // 2 + 20  # the line crosses the middle of the stack
    css = (
        f"§ .pcard{{left:{SIDE_MARGIN + 20}px;width:{WIDE - 40}px;height:150px;background:var(--card);"
        "border:2px solid var(--cardBorder);border-radius:20px}"
        f"§ .strike{{left:{SIDE_MARGIN}px;width:{WIDE}px;top:{middle}px;height:8px;border-radius:4px;background:var(--accent);"
        "transform-origin:0 50%;transform:rotate(-3deg);box-shadow:0 0 24px var(--accent)}"
    )
    body = (
        _label("TỪNG THAM KHẢO Ở SÀN KHÁC", SAFE_TOP + 60)
        + cards
        + rows
        + '<div class="abs strike"></div>'
        + _big(span, first + len(prices) * PRICE_STEP + 60, 64, "var(--textDim)", "rng")
        + _label("GIÁ THAM KHẢO", first + len(prices) * PRICE_STEP + 20, 26)
    )
    arrived = round(0.3 + len(prices) * stagger * 3 + dur, 2)
    anim = [
        f'tl.from("§ .lbl",{{opacity:0,duration:{dur}}},0);',
        f'tl.from("§ .pcard,§ .pr",{{y:70,opacity:0,stagger:{stagger * 3},duration:{dur},ease:"{ease}"}},.3);',
        f'tl.fromTo("§ .strike",{{scaleX:0}},{{scaleX:1,duration:.3,ease:"power2.out"}},{arrived});',
        f'tl.from("§ .rng",{{y:30,opacity:0,duration:{dur},ease:"{ease}"}},{round(arrived + 0.3, 2)});',
    ]
    return _shell("refprice", theme, css, body, anim, seconds)


# --- 9: fitfor ---


def fitfor(ep: dict, theme: dict, seconds: float) -> str:
    ease, dur, stagger = _in(theme)
    warning = ep["warning"]
    css = (
        f"§ .stage{{left:0;top:{SAFE_TOP + 40}px;width:{WIDTH}px;height:620px;perspective:1400px}}"
        + _photo_css(0, 640, 600)
        + CHIP_CSS
    )
    body = (
        '<div class="abs stage"><div class="abs ph"></div></div>'
        + f'<div class="abs chips" style="left:{SIDE_MARGIN}px;width:{WIDE}px;top:{SAFE_TOP + 720}px">'
        + "".join(_chip(v) for v in ep["fit_for"])
        + "</div>"
        + _big(f"DEAL {money(ep['deal']['price'])}", SAFE_TOP + 850, 90, "var(--positive)", "dl", glow=True)
        + (
            f'<div class="abs warn" style="left:{SIDE_MARGIN}px;width:{WIDE}px;top:{SAFE_TOP + 1010}px;text-align:center;'
            'font-weight:900;font-size:38px;color:var(--brand);min-height:48px"></div>'
            if warning
            else ""
        )
    )
    anim = [
        f'tl.fromTo("§ .ph",{{rotationY:-8}},{{rotationY:8,duration:{max(seconds, 1)},ease:"sine.inOut"}},0);',
        f'tl.from("§ .chip",{{scale:0,stagger:{stagger * 2},duration:{dur},ease:"back.out(1.6)",transformOrigin:"50% 50%"}},.4);',
        f'tl.from("§ .dl",{{y:30,opacity:0,duration:{dur},ease:"{ease}"}},.8);',
    ]
    if warning:
        n = len(warning)
        anim += [
            f"const w={{n:0}},text={_js(warning)};",
            f'tl.to(w,{{n:{n},duration:{round(n / 24, 2)},ease:"none",onUpdate(){{'
            'document.querySelector("§ .warn").textContent=text.slice(0,Math.round(w.n))}},1.4);',
        ]
    return _shell("fitfor", theme, css, body, anim, seconds)


# --- 10: progress and what is next (a series) ---


def _cells(s: dict, now: int) -> str:
    """The board: one tile per part, green with its deal price and a SALE flag once hunted, dimmed and locked with
    "CHƯA SĂN" before, the one of this episode in the accent colour with a blinking border."""
    out = []
    for i, cell in enumerate(s["items"]):
        hunted = bool(cell["price"])
        lit = not hunted and i == now
        price = money(cell["price"]) if hunted else "CHƯA SĂN"
        out.append(
            _tile(
                "cell on" if hunted else ("cell now" if lit else "cell"),
                cell["label"],
                f'<span class="cp">{H.escape(price)}</span>',
                dim=not hunted and not lit,
                locked=not hunted and not lit,
                sale=hunted,
                lit=lit,
            )
        )
    return "".join(out)


TILE_STATES = "§ .cell.on{border-color:var(--positive)}§ .cell.on .cp{color:var(--positive);font-weight:900}"


def _board_progress(ep: dict, theme: dict, seconds: float) -> str:
    """The progress scene of a series that has a board (handbook section 5): the 2x4 board of parts that unlock, the
    money spent against the budget, what is left, and what comes next."""
    ease, dur, stagger = _in(theme)
    s = ep["series"]
    done, total, spent = s["done"] + 1, s["total"], s["spent"]
    budget = s.get("budget")
    share = round(min(spent / budget, 1) * 100) if budget else round(done / total * 100)
    css = (
        f"§ .grid{{left:{SIDE_MARGIN}px;width:{WIDE}px;top:{SAFE_TOP + 70}px;display:grid;grid-template-columns:1fr 1fr;"
        "gap:20px}" + TILE_CSS + TILE_STATES + CHIP_CSS
    )
    if budget and budget >= spent:
        left = f"CÒN LẠI {money(budget - spent)}"
    elif budget:
        left = f"VƯỢT NGÂN SÁCH {money(spent - budget)}"
    else:
        left = ""
    base = SAFE_TOP + 660
    body = (
        _label("TIẾN ĐỘ SĂN LINH KIỆN", SAFE_TOP)
        + f'<div class="abs grid">{_cells(s, s["done"])}</div>'
        + f'<div class="abs" style="left:{SIDE_MARGIN}px;width:{WIDE}px;top:{base}px;height:8px;background:var(--cardBorder)">'
        f'<div class="bar" style="width:{share}%;height:100%;background:var(--positive);transform-origin:0 50%"></div></div>'
        + _label(f"{done}/{total} LINH KIỆN · ĐÃ CHI", base + 30, 26)
        + _big(money(spent), base + 70, 96, "var(--positive)", "sum", glow=True)
        + (_label(left, base + 190, 30) if left else "")
        + _big(f"TẬP {ep['episode'] + 1:02d} SĂN GÌ?", base + 280, 80, cls="nx")
        + f'<div class="abs chips" style="left:{SIDE_MARGIN}px;width:{WIDE}px;top:{base + 400}px">'
        + "".join(_chip(v, "accent") for v in s["next"])
        + "</div>"
    )
    anim = [
        f'tl.from("§ .cell",{{scale:.9,opacity:0,stagger:{stagger},duration:{dur},ease:"{ease}"}},0);',
        'tl.from("§ .bar",{scaleX:0,duration:.6,ease:"power2.out"},.5);',
        f'tl.from("§ .sum",{{scale:.8,opacity:0,duration:{dur},ease:"{ease}",transformOrigin:"50% 50%"}},.9);',
        f'tl.from("§ .nx",{{y:40,opacity:0,duration:{dur},ease:"{ease}"}},1.6);',
        f'tl.from("§ .chip",{{y:30,opacity:0,stagger:{stagger},duration:{dur},ease:"{ease}"}},1.9);',
    ]
    if not s["items"][s["done"]]["price"]:  # the part this episode hunts has no price yet: its tile blinks
        anim.append(_pulse(".cell.now"))
    return _shell("progress", theme, css, body, anim, seconds)


def progress(ep: dict, theme: dict, seconds: float) -> str:
    if "items" in ep["series"]:
        return _board_progress(ep, theme, seconds)
    ease, dur, stagger = _in(theme)
    s = ep["series"]
    done, total = s["done"] + 1, s["total"]
    price = ep["deal"]["price"]
    css = (
        f"§ .done{{left:{SIDE_MARGIN + 60}px;width:{WIDE - 120}px;top:{SAFE_TOP + 90}px;height:200px;background:var(--card);"
        "border:2px solid var(--positive);border-radius:10px;display:flex;flex-direction:column;align-items:center;"
        "justify-content:center;gap:10px}" + CHIP_CSS
    )
    body = (
        _label("TIẾN ĐỘ SĂN LINH KIỆN", SAFE_TOP)
        + f'<div class="abs done"><span style="font-weight:900;font-size:44px">{H.escape(ep["part"])}</span>'
        f'<span style="font-weight:900;font-size:40px;color:var(--positive)">{money(price)}</span></div>'
        + f'<div class="abs" style="left:{SIDE_MARGIN + 60}px;width:{WIDE - 120}px;top:{SAFE_TOP + 350}px;height:6px;'
        f'background:var(--cardBorder)"><div class="bar" style="width:{round(done / total * 100)}%;height:100%;'
        'background:var(--positive);transform-origin:0 50%"></div></div>'
        + _label(f"{done}/{total} LINH KIỆN", SAFE_TOP + 380, 26)
        + _label("TỔNG GIÁ DEAL ĐÃ TÌM", SAFE_TOP + 480, 26)
        + _big(money(price), SAFE_TOP + 520, 110, "var(--positive)", "sum", glow=True)
        + _big(f"TẬP {ep['episode'] + 1:02d} SĂN GÌ?", SAFE_TOP + 760, 90, cls="nx")
        + f'<div class="abs chips" style="left:{SIDE_MARGIN}px;width:{WIDE}px;top:{SAFE_TOP + 900}px">'
        + "".join(_chip(v, "accent") for v in s["next"])
        + "</div>"
    )
    anim = [
        f'tl.from("§ .done",{{y:60,opacity:0,duration:{dur},ease:"{ease}"}},0);',
        'tl.from("§ .bar",{scaleX:0,duration:.6,ease:"power2.out"},.4);',
        f'tl.from("§ .sum",{{scale:.8,opacity:0,duration:{dur},ease:"{ease}",transformOrigin:"50% 50%"}},.8);',
        f'tl.from("§ .nx",{{y:40,opacity:0,duration:{dur},ease:"{ease}"}},1.6);',
        f'tl.from("§ .chip",{{y:30,opacity:0,stagger:{stagger},duration:{dur},ease:"{ease}"}},1.9);',
    ]
    return _shell("progress", theme, css, body, anim, seconds)


# --- 11: wrapup (the last part of a series that has a board) ---


def wrapup(ep: dict, theme: dict, seconds: float) -> str:
    """The whole PC summed up (handbook section 3, the closing episode): every part with its deal price, what they cost
    together, what they cost elsewhere and the saving, then the question that opens the next season."""
    ease, dur, stagger = _in(theme)
    s = ep["series"]
    total = s["spent"]
    reference = s.get("reference_total")
    rows = "".join(
        f'<div class="row"><span>{H.escape(c["label"])}</span><span>{H.escape(money(c["price"]) if c["price"] else "–")}</span></div>'
        for c in s["items"]
    )
    css = (
        f"§ .list{{left:{SIDE_MARGIN + 40}px;width:{WIDE - 80}px;top:{SAFE_TOP + 70}px}}"
        "§ .row{display:flex;justify-content:space-between;height:70px;align-items:center;font-weight:900;font-size:34px;"
        "border-bottom:2px solid var(--cardBorder)}§ .row span:last-child{color:var(--positive)}"
    )
    base = SAFE_TOP + 70 + len(s["items"]) * 70 + 50
    saving = reference - total if reference and reference > total else 0
    after = len(s["items"]) * stagger
    body = (
        _label("BỘ PC HOÀN THÀNH", SAFE_TOP)
        + f'<div class="abs list">{rows}</div>'
        + _label("TỔNG GIÁ SĂN ĐƯỢC", base, 26)
        + _big(money(total), base + 40, 100, "var(--positive)", "sum", glow=True)
        + (_label(f"MUA LẺ THƯỜNG {money(reference)}", base + 170, 28) if saving else "")
        + (_big(f"TIẾT KIỆM {money(saving)}", base + 220, 70, "var(--positive)", "save") if saving else "")
        + _big("MÙA SAU BUILD GÌ?", base + 360, 70, cls="nx")
    )
    anim = [
        f'tl.from("§ .row",{{x:-60,opacity:0,stagger:{stagger},duration:{dur},ease:"{ease}"}},0);',
        f'tl.from("§ .sum",{{scale:.8,opacity:0,duration:{dur},ease:"{ease}",transformOrigin:"50% 50%"}},{round(after + 0.3, 2)});',
        f'tl.from("§ .save",{{y:30,opacity:0,duration:{dur},ease:"{ease}"}},{round(after + 0.9, 2)});',
        f'tl.from("§ .nx",{{y:40,opacity:0,duration:{dur},ease:"{ease}"}},{round(after + 1.5, 2)});',
    ]
    return _shell("wrapup", theme, css, body, anim, seconds)


# --- The door ---


def _deal(ep: dict, theme: dict, seconds: float) -> str:
    deal = ep["deal"]
    data = {"reference": max(ep["reference_prices"]), **{k: deal[k] for k in ("price", "saving_text", "tags", "note")}}
    return buildpc.build_deal(data, theme, seconds)


def feature_cues(count: int, cues: list[float] | None) -> list[float] | None:
    """The cues of a features scene's narration ("Điểm đáng chú ý: a, b, c.": a lead phrase, then one per feature) as
    one start per feature, None when the narration was edited into some other shape."""
    if cues and len(cues) == count + 1:
        return cues[1:]
    return cues if cues and len(cues) == count else None


def _features(ep: dict, theme: dict, seconds: float, cues: list[float] | None = None) -> str:
    features = ep["features"]
    return buildpc.build_features({"features": features}, theme, seconds, feature_cues(len(features), cues))


BUILDERS = {
    "intro": intro,
    "question": question,
    "parts": parts,
    "title": title,
    "product": product,
    "refprice": refprice,
    "deal": _deal,
    "features": _features,
    "fitfor": fitfor,
    "progress": progress,
    "wrapup": wrapup,
}


CUED = ("features",)  # the scenes whose hits follow the narration's phrases (audio_cues) when they are known


def _rgba(color: str, alpha: float) -> str:
    """ "#FF7A1A" -> "rgba(255,122,26,.35)"."""
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha:g})".replace("0.", ".")


def build(
    scene_id: str,
    episode: dict,
    seconds: float,
    theme: dict | None = None,
    cues: list[float] | None = None,
    photo: str = "photo.jpg",
    cutout: bool = False,
) -> str:
    """The markup of scene `scene_id` of the checked `episode` lasting `seconds`. `cues`: the second each phrase of the
    scene's narration starts, for the scenes in `CUED`. `photo`: the file name the render gives the scene's photo
    (assets/photo.<its own extension>, so a pasted PNG is photo.png). `cutout`: the photo is a transparent cut-out, so the
    product gets a rim light in the accent colour (a photo with its own background would only glow as a box)."""
    if scene_id not in BUILDERS:
        raise buildpc.invalid(f"Không có cảnh “{scene_id}”")
    theme = theme or buildpc.load_theme(episode["theme"])
    with buildpc.display_of(theme):
        markup = (
            BUILDERS[scene_id](episode, theme, seconds, cues)
            if scene_id in CUED
            else BUILDERS[scene_id](episode, theme, seconds)
        )
    markup = markup.replace("url(assets/photo.jpg)", f"url(assets/{photo})")
    if cutout and scene_id == "product":
        rim = f"#bp{scene_id}.rim .ph{{filter:drop-shadow(0 0 40px {_rgba(theme['colors']['accent'], 0.35)})}}"
        markup = markup.replace(f'class="bp" id="bp{scene_id}"', f'class="bp rim" id="bp{scene_id}"', 1)
        markup = markup.replace("</style>", rim + "</style>", 1)
    return markup


# --- The template's sounds (the sound effects are FFmpeg's own presets, so nothing is licensed) ---


def sfx(scene_id: str, episode: dict, seconds: float, cues: list[float] | None = None) -> list[tuple[str, float]]:
    """The (sound, second) pairs of a scene, each at the moment its motion lands; none that would start in the last
    tenth of the scene. `cues` as for `build`: the features' clicks then land where their pictures do."""
    dur = buildpc.load_theme(episode["theme"])["motion"]["in"]["dur"]
    starts = buildpc.feature_starts(
        len(episode["features"]), seconds, dur, feature_cues(len(episode["features"]), cues)
    )
    table = {
        "intro": [("whoosh", 0.0)],
        "question": [("pop", 0.3), ("swoosh", 1.0)],
        "parts": [("click", 0.3), ("pop", 1.4)],
        "title": [("whoosh", 0.0)],
        "product": [("pop", 0.0)],
        "refprice": [("click", 0.3), ("click", 0.66), ("click", 1.02)],
        "deal": [("rise", 0.4), ("ding", 0.9), ("pop", 1.3)],
        "features": [("click", round(start + dur, 2)) for start in starts],
        "fitfor": [("pop", 0.4), ("click", 1.4)],
        "progress": [("success", 0.8), ("whoosh", 1.6)],
        "wrapup": [("success", 1.2), ("ding", 2.2)],
    }
    return [(name, at) for name, at in table[scene_id] if at < seconds - 0.1 and name in SOUNDS]
