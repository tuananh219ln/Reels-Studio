"""Where a full-width "Ảnh chèn" goes (spec 2026-11-29): across the frame, centred in the room under its scene's text,
so the margin above it equals the margin below it.

Geometry only (layers.render_inset draws it). The web works the same numbers out while something is dragged
(web/src/components/video/preview/inset.ts): keep the two in step.

The crop is "Khung ảnh"'s (framing.py) turned from across to down: a photo that fits the room is kept whole at the
chosen width; one that would lose at most MAX_CROP_RATIO of its height is cut to the room, the cut slid by the member
("Vị trí cắt", the middle when unset); a taller one is shrunk whole.
"""

from dataclasses import dataclass

from .textbox import FRAME_HEIGHT, FRAME_WIDTH

# "auto": under the text; "manual": its top edge where a member dragged it. A layer without either is the old square.
AUTO, MANUAL = "auto", "manual"
LAYOUTS = (AUTO, MANUAL)
AUTO_CROP, NO_CROP = "auto_crop", "no_crop"
FITS = (AUTO_CROP, NO_CROP)
# "Lề trên/dưới", px, and "Cỡ ảnh", percent of the frame's width.
GAP_DEFAULT, GAP_MIN, GAP_MAX = 86, 0, 300
WIDTH_DEFAULT, WIDTH_MIN, WIDTH_MAX = 100, 30, 100
MAX_CROP_RATIO = 0.20  # of the photo's height; a photo losing more is shrunk whole instead
MIN_ROOM = 320  # the photo's smallest room: text placed too low leaves the photo this much, over the text if need be
MAX_ENLARGE = 2.0  # a photo shown larger than this against its own pixels looks blurry: the app warns
WHOLE, CROPPED, SHRUNK = "whole", "cropped", "shrunk"


@dataclass(frozen=True)
class InsetPlan:
    """Where the photo goes in the 1080x1920 frame and which part of it is shown (`crop`, in the photo's own pixels:
    left, top, right, bottom). `box_height` is the room it was fitted into; `tight` says that room was under MIN_ROOM;
    `enlarged` is its shown width against the pixels used."""

    left: int
    top: int
    width: int
    height: int
    case: str  # WHOLE, CROPPED or SHRUNK
    crop: tuple[int, int, int, int]
    box_height: int
    tight: bool
    enlarged: float


def _round(value: float) -> int:
    """Half up, as JavaScript's Math.round, so the web's numbers match."""
    return int(value + 0.5)


def plan_inset(
    photo_width: int,
    photo_height: int,
    text_bottom: int,
    gap: int = GAP_DEFAULT,
    width_pct: int = WIDTH_DEFAULT,
    fit: str = AUTO_CROP,
    crop_pct: float | None = None,
    top: int | None = None,
) -> InsetPlan:
    """The photo of `photo_width` x `photo_height` under a text box ending at `text_bottom` (0: no text). With `top`
    (placed by hand) it hangs there whatever the text does, in the room from there to `gap` above the frame's bottom."""
    room = FRAME_HEIGHT - text_bottom - 2 * gap if top is None else FRAME_HEIGHT - top - gap
    box = max(room, MIN_ROOM)
    wide = _round(FRAME_WIDTH * min(max(width_pct, WIDTH_MIN), WIDTH_MAX) / 100)
    full = wide * photo_height / photo_width
    crop = (0, 0, photo_width, photo_height)
    if _round(full) <= box:
        case, width, height = WHOLE, wide, max(1, _round(full))
    elif fit == AUTO_CROP and (full - box) / full <= MAX_CROP_RATIO + 1e-9:
        case, width, height = CROPPED, wide, box
        used = min(photo_height, _round(photo_width * box / wide))
        slide = 0.5 if crop_pct is None else min(max(crop_pct, 0), 100) / 100
        start = _round((photo_height - used) * slide)
        crop = (0, start, photo_width, start + used)
    else:
        case, width, height = SHRUNK, max(1, _round(box * photo_width / photo_height)), box
    # The room left under the text, split evenly: a photo lower than its room has wider margins, still equal.
    at = text_bottom + (FRAME_HEIGHT - text_bottom - height) // 2 if top is None else top
    return InsetPlan(
        left=(FRAME_WIDTH - width) // 2,
        top=min(max(at, 0), FRAME_HEIGHT - height),
        width=width,
        height=height,
        case=case,
        crop=crop,
        box_height=box,
        tight=room < MIN_ROOM,
        enlarged=width / (crop[2] - crop[0]),
    )
