"""The "Săn Sale Build PC" video (issue #460): ten fixed scenes of motion graphics, one per part of an episode.

Each scene is a "Cảnh động" (motion.py): this module writes its markup from the episode's data and a theme, as
title_motion.py does for the title scene, and the HyperFrames job renders it. FFmpeg still joins the scenes and mixes
the voice and music, so the render core does not change.

Every look (colours, motion speed, glow) comes from a theme file in buildpc_themes/, never from the scene code, so a
second theme is a few lines of JSON with `extends`. A scene's entrance keeps its own speed whatever the scene's
length: only the hold stretches to the narration (`seconds`), so a long voice line never slows the motion.

This module holds the scenes built so far (`deal`, `features`); the others follow the same shape.
"""

import contextvars
import copy
import functools
import html as H
import json
import math
from contextlib import contextmanager
from functools import cache, lru_cache
from pathlib import Path

from PIL import ImageFont

from .errors import ApiError

THEMES = Path(__file__).parent / "buildpc_themes"
WIDTH, HEIGHT = 1080, 1920
SIDE_MARGIN = 60
SAFE_TOP, SAFE_BOTTOM = 290, 1540  # y 15%–80% of 1920: clear of the Reels/TikTok title bar and the caption
MAX_FEATURES = 5
MAX_TAGS = 4
MAX_NOTE = 300
NOTES = {"reason": "lý do chọn", "technical": "điểm kỹ thuật", "drawback": "nhược điểm"}
CUE_LEAD = 0.15  # seconds a picture arrives before the word it shows (a cue from the narration's timing)
MIN_HOLD = 0.4  # seconds a feature stays after its entrance, however short the scene is
ROUND_TO = 10_000  # the counting price steps in tens of thousands, then lands on the exact deal price


def invalid(message: str) -> ApiError:
    return ApiError(422, "invalid_buildpc", message)


# --- Themes ---


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in over.items():
        out[key] = _merge(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


@cache
def _load(name: str) -> dict:
    path = THEMES / f"{name}.json"
    if "/" in name or "\\" in name or not path.is_file():
        raise invalid(f"Không có theme “{name}”")
    theme = json.loads(path.read_text(encoding="utf-8"))
    if theme.get("extends"):
        theme = _merge(_load(theme["extends"]), {k: v for k, v in theme.items() if k != "extends"})
    return theme


DEFAULT_THEME = "orange-hud"  # black and orange: the handbook says not to reuse the rival series' black, red and green


def load_theme(name: str = DEFAULT_THEME) -> dict:
    """The theme `name` with its `extends` chain merged in. A copy, so a caller may edit it."""
    return copy.deepcopy(_load(name))


GRID_PX = 72  # the background grid's cell (spec: 72 px lines, 1 px, white at 6%)
GRID_DRIFT = 15  # px per second the grid slides down
GLOW_LOW, GLOW_HIGH, GLOW_HALF = 0.28, 0.40, 1.5  # the floor glow breathes between these every 3 seconds
ZOOM = 0.06  # the camera slowly pushes in by this much over a scene (Ken Burns)
DUST = 24  # glowing specks rising through the scene


@cache
def _grain() -> str:
    """A small tile of film grain as a data: URI (the same bytes every time, so a scene renders the same frames)."""
    import base64
    import io
    import random

    from PIL import Image

    tile = Image.frombytes("L", (64, 64), random.Random(7).randbytes(64 * 64))
    out = io.BytesIO()
    tile.save(out, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def _display_shadow(theme: dict) -> str:
    """The text-shadow of a theme's big texts: a ring of hard shadows for the outline and a soft glow around it (the "Neon
    game" look of PC Shopee's text, pc_text.py: a dark outline, a cyan glow); "none" for a theme without them."""
    outline, neon = theme["styles"].get("outline"), theme["styles"].get("neon")
    if not outline and not neon:
        return "none"
    shadows = []
    if outline:
        width = outline["width"]
        shadows += [
            f"{round(width * math.cos(k * math.pi / 8))}px {round(width * math.sin(k * math.pi / 8))}px 0 {outline['color']}"
            for k in range(16)
        ]
    if neon:
        shadows.append(f"0 0 {neon['blur']}px rgba({neon['rgb']},{neon['opacity']:g})".replace("0.", "."))
    return ",".join(shadows)


def theme_css(theme: dict) -> str:
    """The theme's colours as CSS variables, the classes every scene shares, and the four background layers (grid, floor
    glow, vignette, grain) that sit under every scene (docs/ux-guidelines.md, "Build PC")."""
    glow = theme["styles"]["glow"]
    variables = "".join(f"--{name}:{value};" for name, value in theme["colors"].items())
    display = theme["fonts"]["display"]
    stack = f'"{display}",' + ('"Be Vietnam Pro",' if display != "Be Vietnam Pro" else "") + "sans-serif"
    # Bungee has one weight: asking it for 900 would only smear it, so its display text is drawn at 400.
    variables += f"--display:{stack};--dw:{400 if display == 'Bungee' else 900};"
    variables += f"--key:{theme['colors'].get('key', theme['colors']['accent'])};--dtext:{_display_shadow(theme)};"
    line = "rgba(255,255,255,.06)"
    return (
        f".bp{{{variables}--glow:0 0 {glow['blur']}px rgba(148,241,196,{glow['opacity']});position:absolute;inset:0;"
        "background:var(--bg);overflow:hidden}"
        ".bp .abs{position:absolute}"
        ".bp .lbl{font-weight:600;letter-spacing:.2em;color:var(--textDim)}"
        ".bp .cam{position:absolute;inset:0}"
        f".bp .layer{{position:absolute;left:0;width:{WIDTH}px;pointer-events:none}}"
        f".bp .l-grid{{top:-{GRID_PX}px;height:{HEIGHT + GRID_PX}px;background-size:{GRID_PX}px {GRID_PX}px;"
        f"background-image:linear-gradient({line} 1px,transparent 1px),linear-gradient(90deg,{line} 1px,transparent 1px)}}"
        f".bp .l-glow{{top:0;height:{HEIGHT}px;opacity:{GLOW_LOW};"
        f"background:radial-gradient(circle 1100px at {WIDTH // 2}px {HEIGHT + 80}px,var(--accent),transparent)}}"
        f".bp .l-shade{{top:0;height:{HEIGHT}px;background:radial-gradient(ellipse at 50% 45%,transparent 55%,rgba(0,0,0,.4) 100%)}}"
        f'.bp .l-grain{{top:0;height:{HEIGHT}px;opacity:.04;background-image:url("{_grain()}")}}'
        ".bp .dust{position:absolute;border-radius:50%;background:var(--text)}"
    )


def stage_layers(sid: str) -> str:
    """The background layers and the rising specks of scene `sid` (the specks' places are fixed by a seeded generator)."""
    import random

    rng = random.Random(f"dust-{sid}")
    specks = "".join(
        f'<i class="dust" style="left:{rng.randint(20, WIDTH - 20)}px;top:{rng.randint(200, HEIGHT - 120)}px;'
        f'width:{(size := rng.randint(3, 7))}px;height:{size}px;opacity:{rng.randint(10, 30) / 100}"></i>'
        for _ in range(DUST)
    )
    layers = "".join(f'<div class="layer l-{name}"></div>' for name in ("grid", "glow", "shade", "grain"))
    return layers + specks


def stage_anim(sid: str, seconds: float) -> list[str]:
    """The motion that never stops while the scene is on: the grid drifts down, the floor glow breathes, the specks
    rise, the camera pushes in. They run for `seconds`, so a scene ends mid-motion, never on a still frame."""
    import random

    rng = random.Random(f"rise-{sid}")
    rise = [round(rng.randint(20, 40) * seconds) for _ in range(DUST)]  # 20-40 px per second
    repeats = max(0, int(seconds / GLOW_HALF) - 1)
    root = f"#bp{sid}"
    return [
        f'tl.fromTo("{root} .l-grid",{{backgroundPositionY:"0px"}},'
        f'{{backgroundPositionY:"{round(GRID_DRIFT * seconds)}px",duration:{seconds:g},ease:"none"}},0);',
        f'tl.fromTo("{root} .l-glow",{{opacity:{GLOW_LOW}}},{{opacity:{GLOW_HIGH},duration:{GLOW_HALF},ease:"sine.inOut",'
        f"repeat:{repeats},yoyo:true}},0);",
        f'tl.to("{root} .dust",{{y:(i)=>-{json.dumps(rise)}[i],duration:{seconds:g},ease:"none"}},0);',
        f'tl.fromTo("{root} .cam",{{scale:1}},{{scale:{1 + ZOOM},duration:{seconds:g},ease:"none",'
        'transformOrigin:"50% 50%"},0);',
    ]


# --- Small helpers ---


def money(value: int) -> str:
    """3400000 -> "3.400.000đ" (the Vietnamese way, whatever the machine's locale)."""
    return f"{value:,}".replace(",", ".") + "đ"


FONT_KEYS = {"Be Vietnam Pro": "be_vietnam", "Bungee": "bungee"}  # a theme's display font -> reels_render.textbox.FONTS
_DISPLAY = contextvars.ContextVar("buildpc_display_font", default="be_vietnam")


@lru_cache(maxsize=64)
def _face(size: int, font: str = "be_vietnam"):
    from reels_render.textbox import FONTS

    return ImageFont.truetype(str(FONTS[font]), size)


@contextmanager
def display_of(theme: dict):
    """While scenes of `theme` are written, `fit_size` measures in the theme's display font (the one the big texts are drawn in)."""
    token = _DISPLAY.set(FONT_KEYS.get(theme["fonts"]["display"], "be_vietnam"))
    try:
        yield
    finally:
        _DISPLAY.reset(token)


def _with_display(function):
    """The builder `function(data, theme, ...)` measures its text in its theme's display font."""

    @functools.wraps(function)
    def wrapper(data, theme, *args, **kwargs):
        with display_of(theme):
            return function(data, theme, *args, **kwargs)

    return wrapper


def fit_size(text: str, width: int, biggest: int, smallest: int = 28, font: str | None = None) -> int:
    """The largest font size, from `biggest` down, at which `text` fits `width` pixels in `font` (a key of
    reels_render.textbox.FONTS; by default the theme's display font, as `display_of` set it)."""
    font = font or _DISPLAY.get()
    for size in range(biggest, smallest, -2):
        if _face(size, font).getlength(text) <= width:
            return size
    return smallest


def _text(value, what: str, longest: int) -> str:
    text = " ".join(str(value or "").split())
    if not text:
        raise invalid(f"Hãy nhập {what}")
    if len(text) > longest:
        raise invalid(f"{what[0].upper() + what[1:]} dài quá {longest} ký tự")
    return text


def _price(value, what: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1000 <= value <= 1_000_000_000:
        raise invalid(f"Hãy nhập {what} bằng số đồng, từ 1.000 đến 1.000.000.000")
    return value


def _rect(raw, what: str) -> tuple[float, float, float, float]:
    """An [x, y, w, h] in 0–1 of the photo, inside it."""
    numbers = isinstance(raw, (list, tuple)) and len(raw) == 4 and all(isinstance(v, (int, float)) for v in raw)
    if not numbers:
        raise invalid(f"{what} phải là 4 số [x, y, rộng, cao] từ 0 đến 1")
    x, y, w, h = (float(v) for v in raw)
    if not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 and 0 < h <= 1 and x + w <= 1.0001 and y + h <= 1.0001):
        raise invalid(f"{what} phải nằm trong ảnh (0 đến 1)")
    return x, y, w, h


def _n(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


# --- Scene 7: deal ---


@_with_display
def build_deal(data: dict, theme: dict, seconds: float) -> str:
    """The price scene: the reference price counts down to the deal price in green with a glow, then the saving, the
    tag chips and a small note. `data`: {"reference": int, "price": int, "saving_text", "tags": [..], "note"?}."""
    start, price = _price(data.get("reference"), "giá tham khảo"), _price(data.get("price"), "giá deal")
    if price >= start:
        raise invalid("Giá deal phải thấp hơn giá tham khảo")
    saving = _text(data.get("saving_text"), "dòng tiết kiệm", 40)
    tags = [_text(t, "thẻ", 24) for t in data.get("tags") or []]
    if len(tags) > MAX_TAGS:
        raise invalid(f"Tối đa {MAX_TAGS} thẻ")
    note = _text(data["note"], "chú thích", 60) if data.get("note") else ""
    motion = theme["motion"]
    ease, dur, stagger, count = motion["in"]["ease"], motion["in"]["dur"], motion["stagger"], motion["countDur"]
    width = WIDTH - 2 * SIDE_MARGIN
    size = fit_size(money(start), width, 170)  # the widest number it shows, so it never overflows while counting
    top = SAFE_TOP + 330
    save_y = top + round(size * 1.25)
    css = (
        f"#bpdeal .price{{left:{SIDE_MARGIN}px;width:{width}px;top:{top}px;text-align:center;font-family:var(--display);font-weight:var(--dw);"
        f"font-size:{size}px;line-height:1.1;color:var(--positive);text-shadow:var(--glow)}}"
        f"#bpdeal .save{{left:{SIDE_MARGIN}px;width:{width}px;top:{save_y}px;text-align:center;font-size:36px}}"
        f"#bpdeal .chips{{left:{SIDE_MARGIN}px;width:{width}px;top:{save_y + 110}px;display:flex;flex-wrap:wrap;"
        "gap:16px;justify-content:center}"
        "#bpdeal .chip{padding:14px 30px;border:2px solid var(--positive);border-radius:40px;background:var(--card);"
        "font-weight:900;font-size:30px;color:var(--positive);white-space:nowrap}"
        f"#bpdeal .note{{left:{SIDE_MARGIN}px;width:{width}px;top:{SAFE_BOTTOM - 40}px;text-align:center;font-size:26px}}"
    )
    peak = f"0 0 {theme['styles']['glow']['blur'] * 2}px rgba(148,241,196,1)"
    counted = round(0.4 + count, 2)
    anim = [
        f"const o={{v:{start}}};",
        f'tl.fromTo("#bpdeal .price",{{scale:.8,opacity:0}},{{scale:1,opacity:1,duration:{dur},ease:"{ease}"}},0);',
        # Steps of ROUND_TO while counting, the exact price when the count is done (also when the player seeks there).
        f'tl.to(o,{{v:{price},duration:{count},ease:"power2.out",onUpdate(){{'
        f"const v=this.progress()>=1?{price}:Math.round(o.v/{ROUND_TO})*{ROUND_TO};"
        'document.querySelector("#bpdeal .price").textContent=new Intl.NumberFormat("vi-VN").format(v)+"đ"}},0.4);',
        f'tl.to("#bpdeal .price",{{textShadow:"{peak}",duration:.15,repeat:5,yoyo:true}},{counted});',
        f'tl.from("#bpdeal .save",{{y:30,opacity:0,duration:{dur},ease:"{ease}"}},{counted});',
    ]
    if tags:
        anim.append(
            f'tl.from("#bpdeal .chip",{{y:40,opacity:0,stagger:{stagger},duration:{dur},ease:"{ease}"}},{counted});'
        )
    if note:
        anim.append(f'tl.from("#bpdeal .note",{{opacity:0,duration:{dur}}},{counted});')
    return (
        f"<style>{theme_css(theme)}{css}</style>"
        f'<div class="bp" id="bpdeal">{stage_layers("deal")}<div class="cam"><div class="abs price">{money(start)}</div>'
        f'<div class="abs save lbl">TIẾT KIỆM {H.escape(saving)}</div>'
        f'<div class="abs chips">{"".join(f"<span class=chip>{H.escape(t)}</span>" for t in tags)}</div>'
        + (f'<div class="abs note lbl">{H.escape(note)}</div>' if note else "")
        + "</div></div>\n<script>\n"
        + "\n".join(anim + stage_anim("deal", seconds))
        + "\n</script>"
    )


# --- Scene 8: features ---

BOX = (90, 460, 900, 640)  # x, y, w, h of the photo box on screen (the photo fills it, cropped to cover)
CHAMFER = 0.12  # a highlight's corners are cut by this share of its shorter side, HUD style


def zoom_of(zoom: tuple[float, float, float, float] | None) -> tuple[float, float, float]:
    """The scale and translation (px, inside the box) that bring the photo's `zoom` rectangle to the box's centre,
    filling the box as far as 3×. Without `zoom` the whole photo shows."""
    if zoom is None:
        return 1.0, 0.0, 0.0
    x, y, w, h = zoom
    scale = min(1 / w, 1 / h, 3.0)
    return scale, BOX[2] / 2 - scale * (x + w / 2) * BOX[2], BOX[3] / 2 - scale * (y + h / 2) * BOX[3]


def _polygon(w: float, h: float) -> str:
    """A rectangle with two opposite corners cut, as a clip-path polygon in percent."""
    cut = CHAMFER * min(w, h)
    cx, cy = cut / w * 100, cut / h * 100
    points = [(cx, 0), (100, 0), (100, 100 - cy), (100 - cx, 100), (0, 100), (0, cy)]
    return "polygon(" + ",".join(f"{_n(px)}% {_n(py)}%" for px, py in points) + ")"


def feature_starts(count: int, seconds: float, dur: float, cues: list[float] | None) -> list[float]:
    """The second each of `count` features begins: `cues` (the seconds the narration says each one, minus a short lead
    so the picture arrives just before the word) when they fit the scene, else an equal share of `seconds`. The first
    without cues begins at 0; a cue list that is the wrong length, out of order, or leaves a feature too little time is
    ignored."""
    equal = [round(i * seconds / count, 2) for i in range(count)]
    if not cues or len(cues) != count:
        return equal
    starts = [round(max(c - CUE_LEAD, 0.0), 2) for c in cues]
    ends = starts[1:] + [seconds]
    if any(b - a < dur + MIN_HOLD for a, b in zip(starts, ends)):
        return equal
    return starts


@_with_display
def build_features(data: dict, theme: dict, seconds: float, cues: list[float] | None = None) -> str:
    """The features scene: the product photo (assets/photo.jpg) in a box; each feature in turn zooms and pans to its
    area, lights it with red highlights (`mix-blend-mode: screen`, inside the zooming view so they follow the photo),
    draws a leader line to its title and shows the title and sub-title. `data`: {"features": [{"title", "sub",
    "zoom": [x, y, w, h]?, "highlight": [[x, y, w, h], ..]?}]}, rectangles in 0–1 of the photo. Each feature gets
    an equal share of `seconds`, or begins at its `cues` second when the narration's timing is known; its entrance
    keeps its speed."""
    features = data.get("features") or []
    if not 1 <= len(features) <= MAX_FEATURES:
        raise invalid(f"Hãy nhập từ 1 đến {MAX_FEATURES} tính năng")
    ease, dur = theme["motion"]["in"]["ease"], theme["motion"]["in"]["dur"]
    per = seconds / len(features)
    if per < dur + MIN_HOLD:
        raise invalid("Cảnh quá ngắn cho từng đó tính năng, hãy bớt tính năng hoặc kéo dài cảnh")
    starts = feature_starts(len(features), seconds, dur, cues)
    bx, by, bw, bh = BOX
    width = WIDTH - 2 * SIDE_MARGIN
    title_y = by + bh + 90
    css = (
        f"#bpfeatures .box{{left:{bx}px;top:{by}px;width:{bw}px;height:{bh}px;overflow:hidden;border:2px solid var(--line);"
        "background:var(--card)}"
        f"#bpfeatures .view{{left:0;top:0;width:{bw}px;height:{bh}px;transform-origin:0 0}}"
        "#bpfeatures .photo{left:0;top:0;width:100%;height:100%;background:url(assets/photo.jpg) center/cover}"
        "#bpfeatures .hl{background:var(--accent);mix-blend-mode:screen;opacity:0}"
        f"#bpfeatures .line{{left:0;top:0;width:{WIDTH}px;height:{HEIGHT}px;opacity:0}}"
        f"#bpfeatures .ft{{left:{SIDE_MARGIN}px;width:{width}px;top:{title_y}px;text-align:center;font-family:var(--display);font-weight:var(--dw);text-shadow:var(--dtext);"
        "color:var(--text);opacity:0}"
        f"#bpfeatures .fs{{left:{SIDE_MARGIN}px;width:{width}px;top:{title_y + 130}px;text-align:center;font-size:30px;"
        "opacity:0}"
    )
    inside, outside = [], []  # highlights go inside the zooming view; titles and lines stay outside it
    anim = ['tl.fromTo("#bpfeatures .box",{opacity:0},{opacity:1,duration:.3},0);']
    for i, feature in enumerate(features):
        title = _text(feature.get("title"), "tên tính năng", 28).upper()
        sub = _text(feature.get("sub"), "mô tả tính năng", 40).upper()
        zoom = _rect(feature["zoom"], "Vùng zoom") if feature.get("zoom") else None
        rects = [_rect(r, "Vùng sáng") for r in feature.get("highlight") or []]
        scale, tx, ty = zoom_of(zoom)
        t0 = starts[i]
        arrived = round(t0 + dur, 2)
        outside.append(
            f'<div class="abs ft f{i}" style="font-size:{fit_size(title, width, 96)}px">{H.escape(title)}</div>'
            f'<div class="abs fs lbl f{i}">{H.escape(sub)}</div>'
        )
        anim.append(
            f'tl.to("#bpfeatures .view",{{scale:{_n(scale)},x:{_n(tx)},y:{_n(ty)},duration:{dur},ease:"power2.inOut"}},{t0});'
        )
        if i:  # the previous feature's highlights, line and texts leave as this one's view arrives
            anim.append(f'tl.to(".f{i - 1},.h{i - 1}",{{opacity:0,duration:.2}},{t0});')
        anim.append(
            f'tl.fromTo(".f{i}.ft,.f{i}.fs",{{y:30,opacity:0}},{{y:0,opacity:1,duration:{dur},ease:"{ease}"}},'
            f"{round(t0 + 0.2, 2)});"
        )
        for x, y, w, h in rects:
            inside.append(
                f'<div class="abs hl h{i}" style="left:{_n(x * bw)}px;top:{_n(y * bh)}px;width:{_n(w * bw)}px;'
                f'height:{_n(h * bh)}px;clip-path:{_polygon(w * bw, h * bh)}"></div>'
            )
        if rects:
            anim.append(f'tl.to(".h{i}",{{opacity:.55,duration:.3}},{arrived});')
            # A leader line from the first highlight's top-right corner, where it lands on screen, to the title.
            x, y, w, _ = rects[0]
            sx = min(max(bx + tx + scale * (x + w) * bw, bx), bx + bw)
            sy = min(max(by + ty + scale * y * bh, by), by + bh)
            turn = title_y - 24
            length = round(abs(turn - sy) + abs(WIDTH / 2 - sx)) + 4
            outside.append(
                f'<svg class="abs line f{i}" viewBox="0 0 {WIDTH} {HEIGHT}"><path '
                f'd="M {_n(sx)} {_n(sy)} L {_n(sx)} {turn} L {WIDTH // 2} {turn}" stroke="var(--accent)" '
                f'stroke-width="5" fill="none" stroke-dasharray="{length}" stroke-dashoffset="{length}"/></svg>'
            )
            anim.append(
                f'tl.set(".line.f{i}",{{opacity:1}},{arrived});'
                f'tl.to(".line.f{i} path",{{strokeDashoffset:0,duration:.6,ease:"power2.out"}},{arrived});'
            )
    return (
        f"<style>{theme_css(theme)}{css}</style>"
        f'<div class="bp" id="bpfeatures">{stage_layers("features")}<div class="cam">'
        '<div class="abs box"><div class="abs view"><div class="abs photo"></div>'
        + "".join(inside)
        + "</div></div>"
        + "".join(outside)
        + "</div></div>\n<script>\n"
        + "\n".join(anim + stage_anim("features", seconds))
        + "\n</script>"
    )


# --- An episode: its data, and the scenes it makes ---

MAX_EPISODE = 999
SPOKEN_DIGITS = ("không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín")


def spoken_price(value: int) -> str:
    """A price as the narrator says it, in the handbook's way ("củ" for a million): 2_700_000 -> "hai củ bảy",
    3_000_000 -> "ba củ"; an odd one keeps numerals the voice reads well (3_450_000 -> "ba củ 450 nghìn"); below a
    million: "700 nghìn". What the screen shows is the exact `money`, so the two never differ."""
    millions, rest = divmod(value, 1_000_000)
    thousands = rest // 1000
    word = SPOKEN_DIGITS[millions] if millions < 10 else str(millions)
    if not millions:
        return f"{thousands} nghìn"
    if not rest:
        return f"{word} củ"
    if rest % 100_000 == 0:
        return f"{word} củ {SPOKEN_DIGITS[rest // 100_000]}"
    return f"{word} củ {thousands} nghìn"


def check_episode(raw) -> dict:
    """An episode's data as stored on the video (videos.buildpc), trimmed and checked, or ApiError 422 saying what to
    change. An episode may stand alone or belong to a series: `series` ({"total", "done", "next": [..]}) is optional,
    and without it the scenes that only make sense in a series are left out (`scene_plan`)."""
    if not isinstance(raw, dict):
        raise invalid("Hãy nhập dữ liệu của tập")
    number = raw.get("episode")
    if isinstance(number, bool) or not isinstance(number, int) or not 1 <= number <= MAX_EPISODE:
        raise invalid(f"Số tập phải từ 1 đến {MAX_EPISODE}")
    theme = str(raw.get("theme") or DEFAULT_THEME)
    load_theme(theme)  # refuses a theme that does not exist
    product = raw.get("product") or {}
    episode = {
        "episode": number,
        "theme": theme,
        "part": _text(raw.get("part"), "tên linh kiện", 24).upper(),
        "product": {
            "brand": _text(product.get("brand"), "hãng", 24).upper(),
            "name": _text(product.get("name"), "tên sản phẩm", 40).upper(),
            "variant": _text(product["variant"], "phiên bản", 24).upper() if product.get("variant") else "",
        },
    }
    references = raw.get("reference_prices")
    if not isinstance(references, list) or not 1 <= len(references) <= 3:
        raise invalid("Hãy nhập từ 1 đến 3 giá tham khảo")
    episode["reference_prices"] = [_price(v, "giá tham khảo") for v in references]
    deal = raw.get("deal") or {}
    episode["deal"] = {
        "price": _price(deal.get("price"), "giá deal"),
        "saving_text": _text(deal.get("saving_text"), "dòng tiết kiệm", 40),
        "tags": [_text(t, "thẻ", 24) for t in deal.get("tags") or []][:MAX_TAGS],
        "note": _text(deal["note"], "chú thích", 60) if deal.get("note") else "",
    }
    if episode["deal"]["price"] >= max(episode["reference_prices"]):
        raise invalid("Giá deal phải thấp hơn giá tham khảo")
    features = raw.get("features")
    if not isinstance(features, list) or not 1 <= len(features) <= MAX_FEATURES:
        raise invalid(f"Hãy nhập từ 1 đến {MAX_FEATURES} tính năng")
    episode["features"] = [_feature(f) for f in features]
    fit = [_text(v, "mục “Hợp với”", 28).upper() for v in raw.get("fit_for") or []]
    episode["fit_for"] = fit[:3]
    episode["warning"] = _text(raw["warning"], "cảnh báo", 60).upper() if raw.get("warning") else ""
    # Notes for the AI that writes the narration (buildpc_script.py); kept only when given, never shown on a scene.
    for key, label in NOTES.items():
        if raw.get(key):
            episode[key] = _text(raw[key], label, MAX_NOTE)
    context = raw.get("context")
    if isinstance(context, dict):
        kept = {k: _text(context[k], k, 80) for k in ("name", "platform", "purpose") if context.get(k)}
        if kept:
            episode["context"] = kept
    if raw.get("series"):
        series = raw["series"]
        total = series.get("total")
        done = series.get("done", 0)
        ok = all(isinstance(v, int) and not isinstance(v, bool) for v in (total, done)) and 1 <= total <= 20
        if not ok or not 0 <= done < total:
            raise invalid("Series cần tổng số linh kiện (1–20) và số đã săn nhỏ hơn tổng")
        upcoming = [_text(v, "gợi ý tập sau", 16).upper() for v in series.get("next") or []][:4]
        episode["series"] = {"total": total, "done": done, "next": upcoming, **_board(series, total)}
    return episode


def _board(series: dict, total: int) -> dict:
    """The board of a series that comes from a configuration (buildpc_config.episode_of): one `items` cell per part
    (its name and the deal price once hunted, None before), the `budget`, the money `spent` (summed from the cells, never
    typed) and, for the last part, the `reference_total` of what the parts cost elsewhere. {} when there is no board."""
    items = series.get("items")
    if not items:
        return {}
    if not isinstance(items, list) or len(items) != total:
        raise invalid("Bảng linh kiện của series cần đủ từng ô")
    cells = []
    for item in items:
        item = item if isinstance(item, dict) else {}
        price = item.get("price")
        cells.append(
            {
                "label": _text(item.get("label"), "tên ô linh kiện", 16).upper(),
                "price": None if price is None else _price(price, "giá ô linh kiện"),
            }
        )
    board = {"items": cells, "spent": sum(c["price"] or 0 for c in cells)}
    if series.get("budget") is not None:
        board["budget"] = _price(series["budget"], "ngân sách")
    if series.get("reference_total") is not None:
        board["reference_total"] = _price(series["reference_total"], "tổng giá tham khảo")
    return board


def is_finale(episode: dict) -> bool:
    """The last part of a series that has a board: its closing scene sums the whole PC up instead of the progress."""
    series = episode.get("series") or {}
    return "items" in series and series["done"] == series["total"] - 1


def default_topic(episode: dict) -> str:
    """The video's topic when the member leaves it empty."""
    return f"Săn Sale Build PC tập {episode['episode']:02d}: {episode['part'].title()}"


def _feature(raw) -> dict:
    """One feature as stored; its rectangles are checked here so a bad one is refused when the episode is made, not
    when the scene renders."""
    if not isinstance(raw, dict):
        raise invalid("Mỗi tính năng cần tên và mô tả")
    out = {"title": _text(raw.get("title"), "tên tính năng", 28), "sub": _text(raw.get("sub"), "mô tả tính năng", 40)}
    if raw.get("zoom"):
        out["zoom"] = list(_rect(raw["zoom"], "Vùng zoom"))
    out["highlight"] = [list(_rect(r, "Vùng sáng")) for r in raw.get("highlight") or []]
    return out


def scene_plan(episode: dict) -> list[dict]:
    """The scenes the episode makes, in order: {"id", "text", "voice"}. "text" is the caption shown in the editor, "voice"
    the narration, filled from the episode and meant to be edited. Scenes that only make sense in a series ("parts",
    "progress") are left out of a standalone episode, and "fitfor" when the episode lists nothing to say there. The last
    part of a series with a board ends with "wrapup", the whole PC summed up, in place of "progress"."""
    product = episode["product"]
    name = " ".join(p for p in (product["brand"], product["name"], product["variant"]) if p)
    best = max(episode["reference_prices"])
    low = min(episode["reference_prices"])
    price = episode["deal"]["price"]
    series = episode.get("series")
    plan = [
        {"id": "intro", "text": "BUILD PC THEO KIỂU SĂN SALE", "voice": "Build PC theo kiểu săn sale."},
        {"id": "question", "text": "MUA CẢ BỘ?", "voice": "Thay vì mua cả bộ một lần, sao không săn từng món?"},
    ]
    if series:
        plan.append(
            {"id": "parts", "text": "DANH SÁCH LINH KIỆN", "voice": f"Một bộ PC gồm {series['total']} món chính."}
        )
    plan += [
        {
            "id": "title",
            "text": f"SĂN SALE BUILD PC · TẬP {episode['episode']:02d}",
            "voice": f"Tập {episode['episode']}: {episode['part'].lower()}.",
        },
        {"id": "product", "text": name, "voice": f"Món hôm nay là {name.title()}."},
        {
            "id": "refprice",
            "text": f"GIÁ THAM KHẢO {money(low).upper()}" + (f" – {money(best).upper()}" if best != low else ""),
            "voice": f"Trên các sàn khác, giá tham khảo khoảng {spoken_price(low)}"
            + (f" đến {spoken_price(best)}." if best != low else "."),
        },
        {
            "id": "deal",
            "text": money(price),
            "voice": f"Nhưng mình săn được giá chỉ {spoken_price(price)}.",
        },
        {
            "id": "features",
            "text": " · ".join(f["title"].upper() for f in episode["features"]),
            "voice": "Điểm đáng chú ý: " + ", ".join(f["title"].lower() for f in episode["features"]) + ".",
        },
    ]
    if episode["fit_for"]:
        plan.append(
            {
                "id": "fitfor",
                "text": " · ".join(episode["fit_for"]),
                "voice": "Hợp với "
                + " hoặc ".join(v.lower() for v in episode["fit_for"])
                + "."
                + (" Nhớ kiểm tra độ tương thích trước khi mua." if episode["warning"] else ""),
            }
        )
    if series and is_finale(episode):
        plan.append(_wrapup(series))
    elif series:
        plan.append(
            {
                "id": "progress",
                "text": f"TIẾN ĐỘ {series['done'] + 1}/{series['total']}",
                "voice": f"Vậy là đã săn xong {series['done'] + 1} trên {series['total']} món."
                + _money_left(series)
                + (" Tập sau, bạn muốn săn món nào?" if series["next"] else ""),
            }
        )
    return plan


def _money_left(series: dict) -> str:
    """ "Đã chi … còn lại …" for a series with a budget; "" otherwise."""
    if "budget" not in series:
        return ""
    left = series["budget"] - series["spent"]
    said = f" Đã chi {spoken_price(series['spent'])}, "
    if left > 0:
        return said + f"còn lại {spoken_price(left)}."
    return said + ("vừa khít ngân sách." if left == 0 else f"vượt ngân sách {spoken_price(-left)}.")


def _wrapup(series: dict) -> dict:
    """The closing scene of a finished PC: what the parts cost together, what they cost elsewhere, and the saving."""
    total = series["spent"]
    voice = f"Vậy là bộ PC đã đủ {series['total']} món. Tổng giá săn được {spoken_price(total)}."
    reference = series.get("reference_total")
    if reference and reference > total:
        voice += f" Nếu mua lẻ như thông thường thì khoảng {spoken_price(reference)}, tiết kiệm {spoken_price(reference - total)}."
    return {"id": "wrapup", "text": "BỘ PC HOÀN THÀNH", "voice": voice + " Mùa sau, anh em muốn mình build bộ gì?"}
