"""Words and music over a finished MP4 ("MP4 tải lên", docs/decisions/2026-11-30-upload-text-music.md): the one
change the app makes to a video built elsewhere. The file's own picture and sound stay; boxes of text are laid over
the picture for their seconds and a song is mixed under the sound.

A box is drawn as a title scene's is (the video's title look, size, case and font), on the 1080×1920 template, then
scaled to the video's own size. Without text the picture is copied untouched, so adding only music takes seconds and
loses nothing.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from . import ffmpeg
from .errors import FFmpegError, InputError
from .grade import GRAIN_CRF, GRAIN_RATE_LIMIT, clip_yavg, compute_gamma, effects_filter, has_normalize
from .graph import AUDIO_RATE, MUSIC_FADE_SECONDS
from .layout import FRAME_HEIGHT, FRAME_WIDTH, Profile, place_box
from .markup import MarkupError, parse_scene_text
from .options import DEFAULT_OPTIONS, RenderOptions
from .textbox import TextFitError, layout_sized, render_box

POSITIONS = ("top", "middle", "bottom")


@dataclass(frozen=True)
class Overlay:
    text: str
    position: str = "top"
    start: float = 0.0
    end: float | None = None  # None: until the video ends
    # Where a member dragged the box (its centre on the template); both None: `position` decides.
    x: int | None = None
    y: int | None = None


def draw_text(text: str, options: RenderOptions = DEFAULT_OPTIONS) -> Image.Image:
    """The box a text is drawn in; raises InputError with the reason when it cannot be drawn."""
    try:
        lines = parse_scene_text(text, options.title_text_case)
        width = options.profile.text_width
        layout = layout_sized(lines, options.title_text_size, True, options.text_font, width)
    except (MarkupError, TextFitError) as err:
        raise InputError(str(err)) from None
    return render_box(layout, options.title_palette())


def corner(overlay: Overlay, size: tuple[int, int], profile: Profile) -> tuple[int, int]:
    """The box's top-left corner on the template, inside the places the apps leave clear (layout.place_box)."""
    width, height = size
    if overlay.x is not None and overlay.y is not None:
        centre = (overlay.x, overlay.y)
    elif overlay.position == "middle":
        centre = (FRAME_WIDTH // 2, FRAME_HEIGHT // 2)
    elif overlay.position == "bottom":
        centre = (FRAME_WIDTH // 2, profile.subtitle_bottom - height // 2)
    else:
        centre = None
    return place_box(width, height, centre, False, profile)


def _facts(ffprobe: str, source: Path) -> tuple[int, int, float, bool]:
    """The shown width and height (a phone's rotation tag swaps them), the seconds and whether it has sound."""
    data = ffmpeg.probe(ffprobe, source)
    streams = data.get("streams", [])
    video = next((one for one in streams if one.get("codec_type") == "video"), None)
    if video is None:
        raise InputError("File không có hình")
    width, height = int(video["width"]), int(video["height"])
    rotation = abs(int(float(video.get("tags", {}).get("rotate", 0) or 0)))
    for side in video.get("side_data_list", []) or []:
        rotation = abs(int(float(side.get("rotation", rotation) or 0)))
    if rotation in (90, 270):
        width, height = height, width
    try:
        seconds = float(video.get("duration") or data["format"]["duration"])
    except (KeyError, TypeError, ValueError):
        raise InputError("Không đọc được thời lượng của file") from None
    return width, height, seconds, any(one.get("codec_type") == "audio" for one in streams)


def _box_picture(overlay: Overlay, options: RenderOptions, size: tuple[int, int], path: Path) -> tuple[int, int]:
    """Draw the overlay's box at the video's scale into `path`; returns its top-left corner on the video."""
    width, height = size
    box = draw_text(overlay.text, options)
    left, top = corner(overlay, box.size, options.profile)
    scale = min(width / FRAME_WIDTH, height / FRAME_HEIGHT)
    scaled = box.resize((max(1, round(box.width * scale)), max(1, round(box.height * scale))), Image.LANCZOS)
    scaled.save(path)
    return (
        round((width - FRAME_WIDTH * scale) / 2 + left * scale),
        round((height - FRAME_HEIGHT * scale) / 2 + top * scale),
    )


def _effects(
    ffmpeg_path: str, source: Path, seconds: float, options: RenderOptions, on_warning: Callable[[str], None] | None
) -> str | None:
    """The video's "Hiệu ứng" as one filter chain, or None when it adds nothing. "Tự cân sáng" measures the sent file's
    median brightness (twice a second); a file that cannot be measured is left as shot, with a warning."""
    if not options.graded:
        return None
    gamma = 1.0
    if options.auto_brightness:
        try:
            gamma = compute_gamma(clip_yavg(ffmpeg_path, source, 0.0, seconds))
        except FFmpegError:
            if on_warning is not None:
                on_warning("Không đo được độ sáng, video giữ nguyên độ sáng gốc")
    normalize = options.normalize_scenes
    if normalize and not has_normalize(ffmpeg_path):
        normalize = False
        if on_warning is not None:
            on_warning("FFmpeg trên máy này không có bộ lọc làm đều sáng, đã bỏ qua")
    return effects_filter(options.color_look, gamma, normalize, options.vignette, options.grain)


def finish_mp4(
    source: Path,
    output: Path,
    work_dir: Path,
    overlays: list[Overlay],
    options: RenderOptions = DEFAULT_OPTIONS,
    music: Path | None = None,
    music_volume: float = 0.25,
    music_start: float = 0.0,
    on_warning: Callable[[str], None] | None = None,
) -> Path:
    """`source` with the video's "Hiệu ứng" (grade.py) and the overlays drawn over it and the music mixed under its
    sound, written to `output`. The effects go on the picture first, so the text keeps its own colours."""
    if any(one.position not in POSITIONS for one in overlays):
        raise InputError("Vị trí chữ phải là trên, giữa hoặc dưới")
    tools = ffmpeg.find_tools()
    width, height, seconds, has_sound = _facts(tools.ffprobe, source)
    total = f"{seconds:.3f}"
    argv = [tools.ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y", "-i", str(source)]
    chains: list[str] = []

    effects = _effects(tools.ffmpeg, source, seconds, options, on_warning)
    previous = "0:v:0"
    if effects:
        # 10-bit and HDR sources are brought to 8-bit 4:2:0 first, so every filter below sees the same thing.
        chains.append(f"[0:v:0]format=yuv420p,{effects}[fx]")
        previous = "fx"
    shown = [one for one in overlays if one.start < seconds]
    for index, overlay in enumerate(shown):
        picture = work_dir / f"text-{index:02d}.png"
        x, y = _box_picture(overlay, options, (width, height), picture)
        argv += ["-i", str(picture)]
        end = seconds if overlay.end is None else min(overlay.end, seconds)
        chains.append(
            f"[{previous}][{index + 1}:v]overlay={x}:{y}:enable='between(t,{overlay.start:.3f},{end:.3f})'[t{index}]"
        )
        previous = f"t{index}"
    if shown or effects:
        # Even sides, which H.264's 4:2:0 needs.
        chains.append(f"[{previous}]scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p[vout]")

    if music is not None:
        # Looped, and from where the member chose in the song.
        argv += ["-stream_loop", "-1", *(["-ss", f"{music_start:.3f}"] if music_start else []), "-i", str(music)]
        fade_start = max(0.0, seconds - MUSIC_FADE_SECONDS)
        bed = "bed" if has_sound else "aout"
        chains.append(
            f"[{len(shown) + 1}:a:0]aresample={AUDIO_RATE},aformat=channel_layouts=stereo,"
            f"volume={music_volume:.4f},atrim=duration={total},"
            f"afade=t=out:st={fade_start:.6f}:d={MUSIC_FADE_SECONDS}[{bed}]"
        )
        if has_sound:
            chains.append(
                f"[0:a:0]aresample={AUDIO_RATE},aformat=channel_layouts=stereo,apad,atrim=duration={total}[own]"
            )
            # amerge + pan adds the two tracks at full level, as in the render (graph.py).
            chains.append("[own][bed]amerge=inputs=2,pan=stereo|c0=c0+c2|c1=c1+c3[aout]")

    if chains:
        argv += ["-filter_complex", ";".join(chains)]
    if shown or effects:
        grain = options.grain != "off"
        argv += ["-map", "[vout]", "-c:v", "libx264", "-preset", "medium", "-crf", str(GRAIN_CRF if grain else 20)]
        argv += list(GRAIN_RATE_LIMIT) if grain else []
    else:
        argv += ["-map", "0:v:0", "-c:v", "copy"]
    if music is not None:
        argv += ["-map", "[aout]", "-c:a", "aac", "-b:a", "160k", "-ar", str(AUDIO_RATE), "-ac", "2"]
    elif has_sound:
        argv += ["-map", "0:a:0", "-c:a", "copy"]
    argv += ["-t", total, "-movflags", "+faststart", "-f", "mp4", str(output)]
    ffmpeg.run(argv, "FFmpeg lỗi khi ghép chữ và nhạc")
    return output
