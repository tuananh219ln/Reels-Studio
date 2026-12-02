import json
import math
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .blur import parse_blur
from .captions import Word
from .effects import COLOR_PRESETS, SCENE_TRANSITIONS
from .errors import InputError
from .framing import COVER, IMAGE_FITS
from .inset import FITS, GAP_MAX, GAP_MIN, LAYOUTS, MANUAL, WIDTH_MAX, WIDTH_MIN
from .layers import (
    ANIMATIONS,
    CARD,
    CARD_WIDTH_DEFAULT,
    CARD_WIDTH_MAX,
    CARD_WIDTH_MIN,
    HALF,
    HALF_HEIGHT_DEFAULT,
    HALF_HEIGHT_MAX,
    HALF_HEIGHT_MIN,
    PHOTO_SHAPES,
    SIZES,
    STICKERS,
    TEXT_STYLES,
    Layer,
    render_layer,
)
from .markup import MarkupError, Run, parse_scene_text
from .sounds import MUSIC_LEVELS, SOUND_VOLUMES, SOUNDS, SceneSound
from .textbox import FRAME_HEIGHT, FRAME_WIDTH

MIN_SCENE_SECONDS = 1
MAX_KEYWORD_LENGTH = 100
MIN_VIDEO_SPEED = 0.5
MAX_VIDEO_SPEED = 2.0


@dataclass(frozen=True)
class Scene:
    label: str
    number: int  # 0 for the title scene, 1-based for content scenes
    first_line: str
    lines: list[list[Run]]  # empty: the scene has no text box
    seconds: float
    image: Path | None
    keywords: tuple[str, ...]
    missing_image: str | None = None  # the "image" value whose file does not exist
    voice: Path | None = None  # narration audio, read over the scene
    video: Path | None = None  # a clip shown instead of a photo
    video_start: float = 0.0  # seconds into the clip where the scene starts
    video_speed: float = 1.0  # how fast the clip plays; the scene's seconds stay its length on screen
    video_loop: bool = False  # "Lặp clip": a clip shorter than the scene starts again from video_start
    voice_text: str = ""  # what the narration says, for captions
    text_position: tuple[int, int] | None = None  # the text box's centre in the frame; None: the template's place
    transition: str | None = None  # into this scene (effects.SCENE_TRANSITIONS); None: the video's
    color: str | None = None  # effects.COLOR_PRESETS; None: as shot
    layers: tuple[Layer, ...] = ()  # text, sticker and photo layers over the scene, in the order they are laid on
    sounds: tuple[SceneSound, ...] = ()  # sound effects heard during the scene
    music_level: str | None = None  # sounds.MUSIC_LEVELS; None: the video's level
    video_sound: bool = False  # the clip's own sound is heard ("Tiếng gốc"); otherwise it is left out
    words: tuple[Word, ...] = ()  # what the clip's sound says, each word's seconds in the clip's own time
    # Boxes of the clip blurred for the whole scene (blur.py): [x, y, width, height] fractions of the 1080x1920 frame.
    video_blur: tuple[tuple[float, float, float, float], ...] = ()
    # How the photo fills the frame (framing.py): "cover" as always, "auto" by its shape, "whole" or "square" forced.
    image_fit: str = COVER
    # Where the square is cut along the photo's longer side, 0 to 1; None: the middle.
    image_crop_offset: float | None = None
    # "Ẩn chữ sau X giây": seconds the text box stays from the scene's start before it fades out; None: all scene.
    text_hold: float | None = None
    # Each narrated word's seconds in the narration (from ElevenLabs), for "Cộng dồn"; empty: estimated.
    voice_words: tuple[Word, ...] = ()
    # PC Shopee's tiers and "Cộng dồn" captions: "top" puts them in the 14–30% zone instead of 62–78%; None: the lower one.
    text_zone: str | None = None


@dataclass(frozen=True)
class Script:
    title: Scene
    scenes: list[Scene]
    # The channel's badge (logo.make_badge) laid on the finished video; None: no logo.
    logo: Path | None = None

    @property
    def all_scenes(self) -> list[Scene]:
        return [self.title, *self.scenes]


def load_script(path: Path) -> Script:
    path = Path(path)
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise InputError(f"Không tìm thấy file kịch bản: {path}") from None
    except UnicodeDecodeError:
        raise InputError(f"{path}: file kịch bản không phải UTF-8") from None
    except OSError as err:
        raise InputError(f"Không đọc được file kịch bản {path}: {err}") from None
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as err:
        raise InputError(f"{path}: JSON lỗi cú pháp ở dòng {err.lineno}, cột {err.colno}: {err.msg}") from None
    return parse_script(data, base_dir=path.parent)


def parse_script(data: object, base_dir: Path) -> Script:
    if not isinstance(data, dict):
        raise InputError('Kịch bản phải là một object JSON có trường "title" và "scenes"')
    if "title" not in data:
        raise InputError('Kịch bản thiếu trường "title" (cảnh tiêu đề)')
    if "scenes" not in data:
        raise InputError('Kịch bản thiếu trường "scenes" (các cảnh nội dung)')
    scenes = data["scenes"]
    if not isinstance(scenes, list):
        raise InputError('Trường "scenes" phải là một danh sách cảnh')
    if not scenes:
        raise InputError('Kịch bản không có cảnh nội dung nào trong "scenes"')

    title = _parse_scene(data["title"], 0, base_dir)
    return Script(
        title=title,
        scenes=[_parse_scene(item, number, base_dir) for number, item in enumerate(scenes, start=1)],
        logo=_parse_logo(data.get("logo"), base_dir),
    )


def _parse_logo(value: object, base_dir: Path) -> Path | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise InputError('"logo" phải là đường dẫn tới ảnh badge PNG')
    path = (base_dir / value).resolve()
    if not path.is_file():
        raise InputError(f"Không tìm thấy ảnh logo: {value}")
    return path


def _parse_scene(item: object, number: int, base_dir: Path) -> Scene:
    label = "Cảnh tiêu đề" if number == 0 else f"Cảnh {number}"
    if not isinstance(item, dict):
        raise InputError(f'{label}: phải là một object có "text", "seconds"')
    for field in ("text", "seconds"):
        if field not in item:
            raise InputError(f'{label}: thiếu trường "{field}"')

    text, seconds, image, voice = item["text"], item["seconds"], item.get("image", ""), item.get("voice", "")
    if not isinstance(text, str):
        raise InputError(f'{label}: "text" phải là chuỗi')
    # bool is a subclass of int, so it has to be excluded explicitly.
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
        raise InputError(f'{label}: "seconds" phải là số, ví dụ 4 hoặc 3.5')
    # JSON numbers are unbounded; absurd values would overflow the frame maths just like Infinity.
    if abs(seconds) > 1e9 or not math.isfinite(seconds):
        raise InputError(f'{label}: "seconds" phải là số hữu hạn')
    if seconds < MIN_SCENE_SECONDS:
        raise InputError(f'{label}: "seconds" phải từ {MIN_SCENE_SECONDS} trở lên (đang là {seconds})')
    if not isinstance(image, str):
        raise InputError(f'{label}: "image" phải là chuỗi đường dẫn ảnh')
    if not isinstance(voice, str):
        raise InputError(f'{label}: "voice" phải là chuỗi đường dẫn file lời đọc')
    voice_text = item.get("voice_text", "")
    if not isinstance(voice_text, str):
        raise InputError(f'{label}: "voice_text" phải là chuỗi')
    if voice.strip() and not (base_dir / voice).is_file():
        raise InputError(f"{label}: không tìm thấy file lời đọc {voice}")
    video, video_start, video_speed = _parse_video(item, label, base_dir)
    text_position = _parse_position(item.get("text_position"), label)
    transition = _parse_preset(item.get("transition"), "transition", SCENE_TRANSITIONS, label)
    if transition is not None and number == 0:
        raise InputError(f'{label}: không có "transition", vì không có cảnh nào trước nó')
    color = _parse_preset(item.get("color"), "color", COLOR_PRESETS, label)
    layers = _parse_layers(item.get("layers"), label, base_dir)
    sounds = _parse_sounds(item.get("sounds"), label)
    music_level = _parse_preset(item.get("music_level"), "music_level", MUSIC_LEVELS, label)
    if video is not None and image.strip():
        raise InputError(f'{label}: chỉ dùng một trong "image" hoặc "video"')
    video_sound = item.get("video_sound", False)
    if not isinstance(video_sound, bool):
        raise InputError(f'{label}: "video_sound" phải là true hoặc false')
    if video_sound and video is None:
        raise InputError(f'{label}: "video_sound" chỉ dùng cho cảnh có "video"')
    words = _parse_words(item.get("words"), label)
    video_blur = parse_blur(item.get("video_blur"), label)
    if video_blur and video is None:
        raise InputError(f'{label}: "video_blur" chỉ dùng cho cảnh có "video"')
    keywords = _parse_keywords(item.get("keywords"), label)
    image_fit = item.get("image_fit", COVER)
    if image_fit not in IMAGE_FITS:
        raise InputError(f'{label}: "image_fit" không hợp lệ: {image_fit!r} (chọn một trong {", ".join(IMAGE_FITS)})')
    crop_offset = item.get("image_crop_offset")
    if crop_offset is not None:
        crop_offset = float(_number(crop_offset, "image_crop_offset", label, 0, 1))
    if (image_fit != COVER or crop_offset is not None) and video is not None:
        raise InputError(f'{label}: "image_fit" và "image_crop_offset" chỉ dùng cho cảnh có ảnh')

    lines = []
    if text.strip():
        try:
            # Kept as typed; the render draws them in the case chosen for the video (render.scene_lines).
            lines = parse_scene_text(text, case="keep")
        except MarkupError as err:
            raise InputError(f"{label}: {err}") from None

    first_line = next(iter(text.splitlines()), "").replace("*", "").strip()
    # The title's first line ("5 MÓN GIÚP") is not a food name, so it is never searched for.
    if not keywords and number > 0 and first_line:
        keywords = (first_line[:MAX_KEYWORD_LENGTH],)

    image_path, missing_image = None, None
    if image.strip():
        if (base_dir / image).is_file():
            image_path = base_dir / image
        else:
            missing_image = image
    return Scene(
        label=label,
        number=number,
        first_line=first_line,
        lines=lines,
        seconds=float(seconds),
        image=image_path,
        keywords=keywords,
        missing_image=missing_image,
        voice=base_dir / voice if voice.strip() else None,
        video=video,
        video_start=video_start,
        video_speed=video_speed,
        video_loop=video is not None and _parse_loop(item, label),
        voice_text=voice_text,
        text_position=text_position,
        transition=transition,
        color=color,
        layers=layers,
        sounds=sounds,
        music_level=music_level,
        video_sound=video_sound,
        words=words,
        video_blur=video_blur,
        image_fit=image_fit,
        image_crop_offset=crop_offset,
        text_hold=_parse_hold(item, label),
        voice_words=_parse_words(item.get("voice_words"), label),
        text_zone=_parse_zone(item, label),
    )


MAX_WORDS = 2000


def _parse_words(value: object, label: str) -> tuple[Word, ...]:
    """The words the clip's sound says, [{"text", "start", "end"}] in the clip's own seconds."""
    if value is None:
        return ()
    if not isinstance(value, list) or len(value) > MAX_WORDS:
        raise InputError(f'{label}: "words" phải là danh sách tối đa {MAX_WORDS} từ')
    words = []
    for number, item in enumerate(value, start=1):
        where = f"{label}, từ {number}"
        if not isinstance(item, dict) or not isinstance(item.get("text"), str):
            raise InputError(f'{where}: phải là một object có "text", "start", "end"')
        start = float(_number(item.get("start"), "start", where, 0, 1e6))
        end = float(_number(item.get("end"), "end", where, start, 1e6))
        words.append(Word(item["text"], start, end))
    return tuple(words)


def _number(value: object, field: str, label: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError(f'{label}: "{field}" phải là số')
    if not low <= value <= high:
        raise InputError(f'{label}: "{field}" phải từ {low:g} đến {high:g} (đang là {value:g})')
    return value


def _parse_layers(value: object, label: str, base_dir: Path) -> tuple[Layer, ...]:
    """A scene's text, sticker and photo layers, in the order they are laid on."""
    if value is None:
        return ()
    if not isinstance(value, list):
        raise InputError(f'{label}: "layers" phải là danh sách lớp')
    layers = []
    for number, item in enumerate(value, start=1):
        where = f"{label}, lớp {number}"
        if not isinstance(item, dict):
            raise InputError(f"{where}: phải là một object")
        kind = item.get("kind")
        if kind not in ("text", "sticker", "photo"):
            raise InputError(f'{where}: "kind" phải là "text", "sticker" hoặc "photo"')
        text, sticker, image = item.get("text", ""), item.get("sticker", ""), item.get("image", "")
        if kind == "text" and (not isinstance(text, str) or not text.strip()):
            raise InputError(f'{where}: lớp chữ cần "text"')
        if kind == "sticker":
            _parse_preset(sticker, "sticker", STICKERS, where)
        if kind == "photo":
            if not isinstance(image, str) or not image.strip():
                raise InputError(f'{where}: lớp ảnh cần "image"')
            if not (base_dir / image).is_file():
                raise InputError(f"{where}: không tìm thấy file ảnh {image}")
        # A photo layer is framed (PHOTO_SHAPES), a half-frame photo (layers.HALF) or a card (layers.CARD).
        photo_styles = {**PHOTO_SHAPES, HALF: None, CARD: None}
        style = _parse_preset(
            item.get("style", "rounded" if kind == "photo" else "outline"),
            "style",
            photo_styles if kind == "photo" else TEXT_STYLES,
            where,
        )
        # A card's size is its width percent; every other layer's `height` is an inset photo's side.
        low, high, default_height = (
            (CARD_WIDTH_MIN, CARD_WIDTH_MAX, CARD_WIDTH_DEFAULT)
            if kind == "photo" and style == CARD
            else (HALF_HEIGHT_MIN, HALF_HEIGHT_MAX, HALF_HEIGHT_DEFAULT)
        )
        layer = Layer(
            kind=kind,
            text=text if kind == "text" else "",
            sticker=sticker if kind == "sticker" else "",
            start=float(_number(item.get("start", 0), "start", where, 0, 1e6)),
            seconds=float(_number(item.get("seconds", 2), "seconds", where, 0.1, 1e6)),
            x=int(_number(item.get("x", FRAME_WIDTH // 2), "x", where, 0, FRAME_WIDTH)),
            y=int(_number(item.get("y", FRAME_HEIGHT // 2), "y", where, 0, FRAME_HEIGHT)),
            size=_parse_preset(item.get("size", "medium"), "size", SIZES, where),
            style=style,
            animation=_parse_preset(item.get("animation", "fade"), "animation", ANIMATIONS, where),
            image=base_dir / image if kind == "photo" else None,
            height=int(_number(item.get("height", default_height), "height", where, low, high)),
            **(_parse_inset(item, where) if kind == "photo" and style == HALF else {}),
        )
        if kind in ("text", "photo"):
            try:
                render_layer(layer)
            except ValueError as err:
                raise InputError(f"{where}: {err}") from None
        layers.append(layer)
    return tuple(layers)


def _parse_inset(item: dict, where: str) -> dict:
    """The full-width layout of an inset photo (inset.py); {} without "inset_layout", the old square."""
    if item.get("inset_layout") is None:
        return {}
    values = {"inset_layout": _parse_preset(item["inset_layout"], "inset_layout", dict.fromkeys(LAYOUTS), where)}
    for name, low, high in (
        ("inset_width_pct", WIDTH_MIN, WIDTH_MAX),
        ("inset_gap_px", GAP_MIN, GAP_MAX),
    ):
        if name in item:
            values[name] = int(_number(item[name], name, where, low, high))
    if "inset_fit" in item:
        values["inset_fit"] = _parse_preset(item["inset_fit"], "inset_fit", dict.fromkeys(FITS), where)
    if item.get("inset_crop_pct") is not None:
        values["inset_crop_pct"] = float(_number(item["inset_crop_pct"], "inset_crop_pct", where, 0, 100))
    if values["inset_layout"] == MANUAL:
        values["inset_top_px"] = int(_number(item.get("inset_top_px"), "inset_top_px", where, 0, FRAME_HEIGHT - 1))
    return values


def _parse_sounds(value: object, label: str) -> tuple[SceneSound, ...]:
    """A scene's sound effects, each from its own second of the scene."""
    if value is None:
        return ()
    if not isinstance(value, list):
        raise InputError(f'{label}: "sounds" phải là danh sách âm thanh')
    sounds = []
    for number, item in enumerate(value, start=1):
        where = f"{label}, âm {number}"
        if not isinstance(item, dict):
            raise InputError(f"{where}: phải là một object")
        sounds.append(
            SceneSound(
                sound=_parse_preset(item.get("sound"), "sound", SOUNDS, where),
                start=float(_number(item.get("start", 0), "start", where, 0, 1e6)),
                volume=_parse_preset(item.get("volume", "normal"), "volume", SOUND_VOLUMES, where),
                gain_db=float(_number(item.get("gain_db", 0), "gain_db", where, -24, 12)),
            )
        )
    return tuple(sounds)


def _parse_preset(value: object, field: str, presets: dict, label: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or value not in presets:
        raise InputError(f'{label}: "{field}" không hợp lệ: {value!r} (chọn một trong {", ".join(presets)})')
    return value


def _parse_position(value: object, label: str) -> tuple[int, int] | None:
    if value is None:
        return None
    if (
        not isinstance(value, list)
        or len(value) != 2
        or not all(isinstance(number, int) and not isinstance(number, bool) for number in value)
        or not (0 <= value[0] <= FRAME_WIDTH and 0 <= value[1] <= FRAME_HEIGHT)
    ):
        raise InputError(f'{label}: "text_position" phải là [x, y] trong khung {FRAME_WIDTH}×{FRAME_HEIGHT}')
    return value[0], value[1]


def _parse_video(item: dict, label: str, base_dir: Path) -> tuple[Path | None, float, float]:
    video, start, speed = item.get("video", ""), item.get("video_start", 0), item.get("video_speed", 1)
    if not isinstance(video, str):
        raise InputError(f'{label}: "video" phải là chuỗi đường dẫn video')
    if isinstance(start, bool) or not isinstance(start, (int, float)) or not math.isfinite(start) or start < 0:
        raise InputError(f'{label}: "video_start" phải là số giây từ 0 trở lên')
    if (
        isinstance(speed, bool)
        or not isinstance(speed, (int, float))
        or not MIN_VIDEO_SPEED <= speed <= MAX_VIDEO_SPEED
    ):
        raise InputError(f'{label}: "video_speed" phải là số từ {MIN_VIDEO_SPEED:g} đến {MAX_VIDEO_SPEED:g}')
    if not video.strip():
        return None, 0.0, 1.0
    if not (base_dir / video).is_file():
        raise InputError(f"{label}: không tìm thấy file video {video}")
    return base_dir / video, float(start), float(speed)


def _parse_loop(item: dict, label: str) -> bool:
    loop = item.get("video_loop", False)
    if not isinstance(loop, bool):
        raise InputError(f'{label}: "video_loop" phải là true hoặc false')
    return loop


def _parse_keywords(value: object, label: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise InputError(f'{label}: "keywords" phải là danh sách từ khóa, ví dụ ["cá kho tộ", "món cá"]')
    keywords = []
    for position, keyword in enumerate(value, start=1):
        if not isinstance(keyword, str):
            raise InputError(f'{label}: từ khóa thứ {position} trong "keywords" phải là chuỗi')
        keyword = keyword.strip()
        if not keyword:
            raise InputError(f'{label}: từ khóa thứ {position} trong "keywords" đang trống')
        if len(keyword) > MAX_KEYWORD_LENGTH:
            raise InputError(f'{label}: từ khóa thứ {position} trong "keywords" dài quá {MAX_KEYWORD_LENGTH} ký tự')
        keywords.append(keyword)
    return tuple(keywords)


def write_scene_image(path: Path, number: int, image: str) -> None:
    """Set one scene's "image" in the script file, replacing the file atomically."""
    data = json.loads(path.read_text(encoding="utf-8"))
    target = data["title"] if number == 0 else data["scenes"][number - 1]
    target["image"] = image
    handle, temp_name = tempfile.mkstemp(prefix=f".{path.stem}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        os.replace(temp_name, path)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


MIN_TEXT_HOLD = 1.0
MAX_TEXT_HOLD = 6.0


def _parse_hold(item: dict, label: str) -> float | None:
    hold = item.get("text_hold_sec")
    if hold is None:
        return None
    if isinstance(hold, bool) or not isinstance(hold, (int, float)) or not MIN_TEXT_HOLD <= hold <= MAX_TEXT_HOLD:
        raise InputError(f'{label}: "text_hold_sec" phải là số từ {MIN_TEXT_HOLD:g} đến {MAX_TEXT_HOLD:g}')
    return float(hold)


TEXT_ZONES = ("top", "bottom")


def _parse_zone(item: dict, label: str) -> str | None:
    zone = item.get("text_zone")
    if zone is None:
        return None
    if zone not in TEXT_ZONES:
        raise InputError(f'{label}: "text_zone" phải là "top" hoặc "bottom"')
    return zone
