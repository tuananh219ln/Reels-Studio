"""The video's own look ("Hiệu ứng"): a colour look for fashion and product videos, an automatic brightness fix, film
grain and a soft vignette. Each is a named preset (never a free slider), and every one defaults to off, so a video
saved before them renders exactly as it did.

It is drawn on each scene's picture before the text box goes on, so the text keeps its own colours and stays sharp.
The order is fixed: brightness, normalize, colour look, vignette, grain (docs/decisions/2026-12-02-video-effects.md).
"""

import math
import re
import statistics
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image

from .errors import FFmpegError


@dataclass(frozen=True)
class ColorLook:
    label: str
    filter: str | None  # an FFmpeg filter chain; None: as shot


COLOR_LOOKS: dict[str, ColorLook] = {
    "none": ColorLook("Không", None),
    "product_true": ColorLook("Chuẩn màu SP", "eq=saturation=0.92:contrast=1.03"),
    "lookbook_warm": ColorLook("Lookbook ấm", "colorbalance=rs=.04:bs=-.04:rh=.03,eq=saturation=0.88"),
    "editorial_clean": ColorLook(
        "Editorial trong", "eq=brightness=0.02:contrast=1.06:saturation=0.9,colorbalance=bs=.03"
    ),
    "vintage_film": ColorLook("Vintage film", "curves=preset=lighter,colorbalance=rs=.05:bs=-.05,eq=saturation=0.8"),
}
# Film grain's `noise` strength (alls); "off" adds no filter.
GRAIN_STRENGTH: dict[str, int] = {"off": 0, "light": 4, "medium": 6, "strong": 10}
VIGNETTE_FILTER = "vignette=PI/5"
NORMALIZE_FILTER = "normalize=smoothing=24:strength=0.3"
TARGET_YAVG = 125.0  # the brightness every scene is brought to, on FFmpeg's 0–255 scale
GAMMA_MIN, GAMMA_MAX = 0.8, 1.4
GAMMA_DEADZONE = 0.03  # |gamma - 1| below this is left alone
SAMPLES_PER_SECOND = 2
GRAIN_CRF = 18  # grain eats bitrate; the template's own CRF is 20
GRAIN_RATE_LIMIT = ("-maxrate", "12M", "-bufsize", "24M")
YAVG = re.compile(r"lavfi\.signalstats\.YAVG=([0-9.]+)")


def compute_gamma(yavg: float, target: float = TARGET_YAVG) -> float:
    """The `eq` gamma that moves a picture of average brightness `yavg` to `target` (eq draws out = in^(1/gamma)); 1
    when the change would be too small to see."""
    shown = min(max(yavg, 8.0), 247.0) / 255
    gamma = math.log(shown) / math.log(target / 255)
    gamma = min(max(gamma, GAMMA_MIN), GAMMA_MAX)
    return 1.0 if abs(gamma - 1) < GAMMA_DEADZONE else round(gamma, 3)


def effects_filter(
    color_look: str,
    gamma: float = 1.0,
    normalize: bool = False,
    vignette: bool = False,
    grain: str = "off",
    own_color: str | None = None,
) -> str | None:
    """The look as one filter chain, or None when it adds nothing. A scene's own colour preset (`own_color`, a filter
    chain) takes the place of the video's colour look."""
    parts: list[str] = []
    if gamma != 1:
        parts.append(f"eq=gamma={gamma:g}")
    if normalize:
        parts.append(NORMALIZE_FILTER)
    if look := own_color or COLOR_LOOKS[color_look].filter:
        parts.append(look)
    if vignette:
        parts.append(VIGNETTE_FILTER)
    if strength := GRAIN_STRENGTH[grain]:
        parts.append(f"noise=alls={strength}:allf=t+u")
    return ",".join(parts) or None


def photo_yavg(path: Path) -> float:
    """A photo's average brightness on FFmpeg's limited-range 0–255 scale (the scale `signalstats` reports)."""
    with Image.open(path) as picture:
        small = picture.convert("L").resize((64, 64))
    mean = sum(small.tobytes()) / (64 * 64)
    return 16 + mean * 219 / 255


def clip_yavg(ffmpeg: str, path: Path, start: float, seconds: float) -> float:
    """A clip's median brightness over `seconds` from `start`, sampled twice a second; the median shrugs off a few
    flashing or black frames. Raises FFmpegError when nothing could be measured."""
    sampled = f"fps={SAMPLES_PER_SECOND}" if seconds >= 1 else "null"
    argv = [
        ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{max(seconds, 0.1):.3f}",
        "-i", str(path), "-vf",
        f"scale=270:-2,format=yuv420p,{sampled},signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
        "-f", "null", "-",
    ]  # fmt: skip
    result = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace")
    values = [float(found) for found in YAVG.findall(result.stdout)]
    if result.returncode != 0 or not values:
        raise FFmpegError("Không đo được độ sáng của clip:", result.stderr.strip()[-300:])
    return statistics.median(values)


@lru_cache(maxsize=4)
def has_normalize(ffmpeg: str) -> bool:
    """Whether this FFmpeg has the `normalize` filter (4.3 and later)."""
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-filters"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    return re.search(r"\bnormalize\b", result.stdout) is not None
