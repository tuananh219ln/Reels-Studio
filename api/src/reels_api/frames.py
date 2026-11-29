"""Scene previews and the video thumbnail, drawn with reels_render's own text box code.

The renderer's first frame of a scene is the photo fitted to 1080×1920 at zoom 1.00 (cover-cropped, or laid over its
blurred copy by "Khung ảnh": reels_render.framing) or the clip's frame at its start time, with the text box on top, so
this is exactly that frame for the title scene (which has no fade-in).
"""

import io
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from reels_render.captions import Word
from reels_render.cumulative import chunks, estimate_words, narration_steps, plan_cumulative, render_cumulative
from reels_render.framing import COVER, Framing, choose_kind, frame_photo, is_blurry, plan_frame, unpadded
from reels_render.layout import DEFAULT_PROFILE, PROFILES, place_box
from reels_render.markup import MarkupError, parse_scene_text
from reels_render.options import DEFAULT_OPTIONS, RenderOptions
from reels_render.pc_text import PAD
from reels_render.render import tier_corner, tier_picture
from reels_render.textbox import (
    FRAME_HEIGHT,
    FRAME_WIDTH,
    layout_sized,
    render_box,
    shade_band,
)
from reels_render.timeline import VOICE_LEAD

from .script_rules import text_problem

THUMBNAIL_SIZE = (540, 960)


Centre = list[int] | tuple[int, int] | None


def tiered(options: RenderOptions, is_title: bool, last: bool = False) -> bool:
    """PC Shopee's compact text draws this scene's text (the title in three tiers, a content scene's in two; never the
    last scene's call to action, which keeps its box): the same rule as reels_render.render.tier_picture."""
    if is_title:
        return options.title_layout == "three_tier"
    return options.scene_text_layout == "two_tier"


def captioned(options: RenderOptions, is_title: bool, last: bool, narration: str) -> bool:
    """ "Cộng dồn" replaces this scene's text: a content scene that is not the last and has a narration to read."""
    return options.captions == "cumulative" and not is_title and not last and bool(narration.strip())


@lru_cache(maxsize=16)
def cumulative_pictures(
    narration: str,
    voice_words: tuple[tuple[str, float, float], ...],
    narration_seconds: float,
    scene_seconds: float,
    marked: frozenset[str],
    style: str,
    zone: str | None,
    profile: str = DEFAULT_PROFILE,
) -> tuple[tuple[float, float, bytes, int, int, int, int], ...]:
    """What the studio's player lays over a "Cộng dồn" scene, one entry per step: its seconds into the scene, the PNG of
    the phrase so far and where it goes (left, top, width, height in the 1080×1920 frame). The narration starts after
    the render's VOICE_LEAD (0.2 s) and lasts `narration_seconds` (the made MP3's, else an estimate)."""
    steps = narration_steps(
        narration, [Word(*word) for word in voice_words], VOICE_LEAD, narration_seconds, scene_seconds, marked
    )
    made = []
    for step in steps:
        picture, (left, top) = render_cumulative(step.lines, style, zone, PROFILES[profile])
        buffer = io.BytesIO()
        picture.save(buffer, "PNG")
        made.append((step.start, step.end, buffer.getvalue(), left, top, picture.width, picture.height))
    return tuple(made)


def tier_box(
    text: str, is_title: bool, options: RenderOptions, centre: Centre, last: bool, zone: str | None
) -> tuple[Image.Image, tuple[int, int]] | None:
    """The picture of PC Shopee's tiers for the text and its corner, as the render lays it; None when the text is not
    drawn so or cannot be read."""
    if not tiered(options, is_title, last):
        return None
    try:
        lines = parse_scene_text(text, "upper")
    except MarkupError:
        return None
    picture = tier_picture(lines, 0 if is_title else 1, 2, options)
    if picture is None:
        return None
    where = tuple(centre) if centre else None
    return picture, tier_corner(picture, 0 if is_title else 1, where, zone, options.profile)


def caption_preview(
    narration: str, options: RenderOptions, zone: str | None
) -> tuple[Image.Image, tuple[int, int]] | None:
    """What "Cộng dồn" shows once its first phrase is complete, drawn still: the preview cannot play the words in."""
    words = estimate_words(narration, 0.0, max(2.0, 0.35 * len(narration.split())))
    if not words:
        return None
    done = chunks(words)[0][-1].end
    steps = [step for step in plan_cumulative(words, 9999.0) if step.start < done]
    return render_cumulative(steps[-1].lines, options.pc_style, zone, options.profile) if steps else None


def text_box(
    text: str,
    is_title: bool,
    options: RenderOptions = DEFAULT_OPTIONS,
    centre: Centre = None,
    last: bool = False,
    zone: str | None = None,
) -> tuple[Image.Image, tuple[int, int]]:
    """The exact RGBA box image render_video overlays for this scene, and where it goes."""
    if (tiers := tier_box(text, is_title, options, centre, last, zone)) is not None:
        return tiers
    case = options.title_text_case if is_title else options.text_case
    layout = layout_sized(
        parse_scene_text(text, case),
        options.title_text_size if is_title else options.text_size,
        is_title,
        options.text_font,
        options.profile.text_width,
    )
    palette = options.title_palette() if is_title else options.scene_palette()
    position = tuple(centre) if centre else None
    return render_box(layout, palette), place_box(layout.width, layout.height, position, is_title, options.profile)


@lru_cache(maxsize=1024)
def text_rect(
    text: str, is_title: bool, options: RenderOptions, centre: tuple[int, int] | None, last: bool, zone: str | None
) -> tuple[int, int, int, int] | None:
    """Where a scene's text is drawn in the frame (left, top, right, bottom), without the compact text's clear margin;
    None without text or while it cannot render."""
    if not text.strip():
        return None
    try:
        box, (left, top) = text_box(text, is_title, options, centre, last, zone)
    except ValueError:  # a broken mark or a text too long for its box: the text's own check says so
        return None
    inset = PAD if tiered(options, is_title, last) else 0
    return left + inset, top + inset, left + box.width - inset, top + box.height - inset


def text_height(text: str, is_title: bool, options: RenderOptions = DEFAULT_OPTIONS, last: bool = False) -> int:
    """The height of the scene's text box as the render lays it; 0 without text or while it cannot render."""
    if text.strip() and (tiers := tier_box(text, is_title, options, None, last, None)) is not None:
        return tiers[0].height
    size = options.title_text_size if is_title else options.text_size
    case = options.title_text_case if is_title else options.text_case
    width = options.profile.text_width
    if not text.strip() or text_problem(text, is_title, size, case, options.text_font, width) is not None:
        return 0
    return layout_sized(parse_scene_text(text, case), size, is_title, options.text_font, width).height


@lru_cache(maxsize=1024)
def _photo_facts(path: str) -> tuple[tuple[int, int], tuple[int, int], bool] | None:
    """The upright photo's size, its size with its padding taken off, and whether it looks blurry once framed; a
    stored photo never changes under its key, so it is measured once per process. None for a file that cannot be
    read."""
    try:
        with Image.open(path) as source:
            source.load()
            upright = ImageOps.exif_transpose(source).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        return None
    picture = unpadded(upright, "auto")
    return upright.size, picture.size, is_blurry(picture)


def _photo_size(path: str, stripped: bool) -> tuple[int, int] | None:
    """The upright photo's size, after its padding is taken off when `stripped`; None for a file that cannot be read."""
    facts = _photo_facts(path)
    return None if facts is None else facts[1 if stripped else 0]


def photo_size(path: Path) -> tuple[int, int] | None:
    """The upright photo's size as stored; None for a file that cannot be read."""
    return _photo_size(str(path), False)


def photo_blurry(path: Path) -> bool:
    """ "Ảnh mờ, nên thay ảnh khác": the photo still looks soft at the frame's width (reels_render.framing.is_blurry);
    False for a file that cannot be read (that has its own reason)."""
    facts = _photo_facts(str(path))
    return facts is not None and facts[2]


def plan_photo(
    path: Path,
    fit: str,
    text: str,
    is_title: bool,
    options: RenderOptions = DEFAULT_OPTIONS,
    centre: Centre = None,
    crop_offset: float | None = None,
    reserve: int | None = None,
) -> tuple[Framing, tuple[int, int]] | None:
    """How the render frames the photo at `path` (reels_render.framing), and the photo's (unpadded) size; None for a
    file that cannot be read."""
    size = _photo_size(str(path), fit != COVER)
    if size is None:
        return None
    height = text_height(text, is_title, options)
    where = tuple(centre) if centre else None
    return plan_frame(*size, fit, height, where, crop_offset, reserve, options.profile), size


def is_framed(path: Path, fit: str) -> bool:
    """The render lays the photo at `path` over its blurred copy for `fit`, not filling the frame; False for a file
    that cannot be read."""
    size = _photo_size(str(path), fit != COVER)
    return size is not None and fit != COVER and choose_kind(*size, fit) != COVER


def compose_frame(
    image: Path | Image.Image,
    text: str,
    is_title: bool,
    options: RenderOptions = DEFAULT_OPTIONS,
    centre: Centre = None,
    under: list[tuple[Image.Image, tuple[int, int]]] | None = None,
    fit: str = COVER,
    crop_offset: float | None = None,
    show_text: bool = True,
    reserve: int | None = None,
    last: bool = False,
    zone: str | None = None,
    narration: str = "",
    live: bool = False,
) -> Image.Image:
    """The fitted photo (or clip frame) plus the text box; no box without text or while the text cannot render.
    `under`: pictures laid on the frame under the text box, at their corners (a card, as the render lays it). `fit`,
    `crop_offset` and `reserve` (the video's tallest framed text box) frame a photo as the render does (reels_render.framing); `show_text` False leaves the
    box out but still frames the photo around it, for dragging the box."""
    if isinstance(image, Image.Image):
        upright = image.convert("RGB")
    else:
        with Image.open(image) as source:
            source.load()
            upright = ImageOps.exif_transpose(source).convert("RGB")
    if fit == COVER:
        frame = ImageOps.fit(upright, (FRAME_WIDTH, FRAME_HEIGHT), Image.Resampling.BICUBIC, centering=(0.5, 0.5))
    else:
        position = tuple(centre) if centre else None
        frame, framing = frame_photo(
            upright, fit, text_height(text, is_title, options, last), position, crop_offset, reserve, options.profile
        )
        centre = centre or framing.text_centre
    for picture, corner in under or []:
        frame.paste(picture, corner, picture if picture.mode == "RGBA" else None)
    size = options.title_text_size if is_title else options.text_size
    case = options.title_text_case if is_title else options.text_case
    if show_text and captioned(options, is_title, last, narration):
        # The words come in one by one in the MP4; the preview shows the first phrase whole, in the lower or upper zone.
        # `live`: the studio's player lays the words over it by itself, so none is drawn here.
        if not live and (shown := caption_preview(narration, options, zone)) is not None:
            frame.paste(shown[0], shown[1], shown[0])
    elif show_text and text.strip():
        drawn = tier_box(text, is_title, options, centre, last, zone)
        if drawn is None:
            width = options.profile.text_width
            if text_problem(text, is_title, size, case, options.text_font, width) is None:
                drawn = text_box(text, is_title, options, centre)
        if drawn is not None:
            box, position = drawn
            if options.text_shade and not is_title:
                band, first = shade_band(position[1], position[1] + box.height)
                frame.paste(band, (0, first), band)
            frame.paste(box, position, box)
    return _yuv420(frame)


def _yuv420(frame: Image.Image) -> Image.Image:
    """Halve the colour resolution like the MP4's yuv420p does; the red/yellow text edges otherwise differ."""
    luma, *chroma = frame.convert("YCbCr").split()
    half = (frame.width // 2, frame.height // 2)
    chroma = [
        plane.resize(half, Image.Resampling.BOX).resize(frame.size, Image.Resampling.BILINEAR) for plane in chroma
    ]
    return Image.merge("YCbCr", (luma, *chroma)).convert("RGB")


def jpeg_bytes(image: Image.Image, quality: int = 90) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality)
    return buffer.getvalue()


def thumbnail_bytes(
    image: Path | Image.Image, title_text: str, options: RenderOptions = DEFAULT_OPTIONS, centre: Centre = None
) -> bytes:
    """Drawn with the video's text box choices (video_options.render_options) and the title's place."""
    frame = compose_frame(image, title_text, is_title=True, options=options, centre=centre)
    return jpeg_bytes(frame.resize(THUMBNAIL_SIZE, Image.Resampling.LANCZOS), quality=85)
