"""The "Tự viết" script format (docs/content.md#self-written-scripts), and the only code that reads it: the create
dialog's preview, "Import .txt", the api and the MCP server all come here.

Blocks are separated by blank lines; the first block of a file (or the topic box) is the title scene. In a block, a
line starting with "Đọc:" is narration, one starting with "Tìm:" holds the photo keywords (commas between, the most
specific first), and every other line is on-screen text.

Pure functions, no I/O.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from reels_render.timeline import fit_seconds

from .script_rules import MAX_SCENE_WORDS, MAX_TITLE_WORDS, banned_hits, count_words

MAX_SCRIPT_LENGTH = 5000
MAX_SCENES = 12  # content scenes, neither the title nor the app's closing scene
MAX_KEYWORDS_LENGTH = 200  # a block's "Tìm:" line
MAX_KEYWORDS = 10
MAX_KEYWORD_LENGTH = 100
TITLE_SECONDS = 3  # as the script job gives the title scene
SCENE_SECONDS = 4
# The narration's length in words (docs/content.md), the same the scene's "Lời đọc" counter asks for.
VOICE_WORDS = (8, 15)
TITLE_VOICE_WORDS = (8, 12)
# A rough reading speed for the estimate before any voice is made: 150 words run about 50 seconds.
WORDS_PER_SECOND = 3.0

# "Doc:" and "Tim:" are the unaccented spellings; "tim:" and "TIM:" stay on-screen text, "tim" being the heart.
VOICE_LINE = re.compile(r"^(?:(?i:đọc)|[Dd]oc)\s*:\s*(.*)$")
KEYWORD_LINE = re.compile(r"^(?:(?i:tìm)|Tim)\s*:\s*(.*)$")
BLOCK_BREAK = re.compile(r"\n\s*\n")


@dataclass
class ScriptScene:
    text: str = ""
    voice: str = ""
    keywords: list[str] = field(default_factory=list)
    keywords_cut: bool = False  # the "Tìm:" line was over a limit and lost words


def normalise(text: str) -> str:
    """NFC, no byte order mark, "\\n" newlines and no space at a line's end."""
    text = unicodedata.normalize("NFC", text.replace("﻿", "")).replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in text.split("\n"))


def keywords_of(line: str) -> tuple[list[str], bool]:
    """The keywords of a comma-separated line, whole ones from the front up to the limits, and whether any was cut."""
    kept: list[str] = []
    cut = False
    for item in (" ".join(part.split()) for part in line.split(",")):
        if not item:
            continue
        if len(item) > MAX_KEYWORD_LENGTH:
            item, cut = item[:MAX_KEYWORD_LENGTH].rstrip(), True
        if len(kept) == MAX_KEYWORDS or len(", ".join([*kept, item])) > MAX_KEYWORDS_LENGTH:
            return kept, True
        kept.append(item)
    return kept, cut


def _block(lines: list[str]) -> ScriptScene:
    shown, spoken, searched = [], [], []
    for line in lines:
        line = " ".join(line.split())
        if voice := VOICE_LINE.match(line):
            spoken.append(voice.group(1).strip())
        elif search := KEYWORD_LINE.match(line):
            searched.append(search.group(1))
        elif line:
            shown.append(line)
    keywords, cut = keywords_of(", ".join(searched))
    return ScriptScene("\n".join(shown), " ".join(part for part in spoken if part), keywords, cut)


def parse_script(script: str) -> list[ScriptScene]:
    """One scene per block, in order; a block with only "Đọc:" or "Tìm:" lines is a scene with no text."""
    return [_block(part.split("\n")) for part in BLOCK_BREAK.split(normalise(script)) if part.strip()]


def parse_title(topic: str) -> ScriptScene:
    """The topic box: one block, whatever blank lines it holds."""
    return _block(normalise(topic).split("\n"))


def scene_of(text: str, voice: str = "", keywords: list[str] | None = None) -> ScriptScene:
    """A scene given field by field (MCP, the AI's split): cleaned as a block's lines are."""
    shown = [" ".join(line.split()) for line in normalise(text).split("\n")]
    kept, cut = keywords_of(", ".join(normalise(word).replace("\n", " ") for word in keywords or []))
    return ScriptScene("\n".join(line for line in shown if line), " ".join(normalise(voice).split()), kept, cut)


def format_scene(scene: ScriptScene) -> str:
    """The scene as a block of the format."""
    lines = [scene.text] if scene.text else []
    if scene.voice:
        lines.append(f"Đọc: {scene.voice}")
    if scene.keywords:
        lines.append(f"Tìm: {', '.join(scene.keywords)}")
    return "\n".join(lines)


def is_formatted(text: str) -> bool:
    """A file already in the format: at least one "Đọc:" line. Anything else is a raw transcript."""
    return any(VOICE_LINE.match(line.strip()) for line in normalise(text).split("\n"))


def split_first_block(text: str) -> tuple[str, str]:
    """A normalised file as its title block and the rest, each left as written, for the two boxes."""
    parts = BLOCK_BREAK.split(text.strip(), maxsplit=1)
    return parts[0].strip(), parts[1].strip() if len(parts) > 1 else ""


def too_many(count: int) -> str | None:
    return f"Kịch bản có {count} cảnh, tối đa {MAX_SCENES}" if count > MAX_SCENES else None


@dataclass
class Review:
    seconds: float  # the estimated length
    warnings: list[str]


def _spoken_seconds(scene: ScriptScene, base: float) -> float:
    words = count_words(scene.voice or scene.text)  # with no "Đọc:" line the app reads the text
    return fit_seconds(base, words / WORDS_PER_SECOND if words else None)


def review(
    title: ScriptScene,
    scenes: list[ScriptScene],
    banned_words: list[str],
    total_range: tuple[float, float],
    scene_range: tuple[float, float],
    closing_seconds: float | None = None,
) -> Review:
    """What a member should look at before creating, none of it blocking: the yellow warnings of the pre-render checks
    (script_rules) read from the script, plus the narration's length. `closing_seconds`: the length of the closing
    scene the app adds after `scenes`, which counts as a scene and in the total."""
    total = _spoken_seconds(title, TITLE_SECONDS) + sum(_spoken_seconds(scene, SCENE_SECONDS) for scene in scenes)
    count = len(scenes)
    if closing_seconds is not None:
        total, count = total + closing_seconds, count + 1
    total = round(total, 1)
    warnings = []
    low, high = scene_range
    if count and not low <= count <= high:
        warnings.append(f"Có {count} cảnh nội dung, công thức kênh là {low:g}–{high:g} cảnh")
    low, high = total_range
    if scenes and not low <= total <= high:
        warnings.append(f"Độ dài ước tính {total:g} giây, nên trong khoảng {low:g}–{high:g} giây")
    for number, scene in enumerate([title, *scenes]):
        label = f"Cảnh {number}" if number else "Cảnh tiêu đề"
        words, limit = count_words(scene.text), MAX_SCENE_WORDS if number else MAX_TITLE_WORDS
        if words > limit:
            warnings.append(f"{label}: chữ có {words} từ, nên tối đa {limit} từ")
        spoken, (least, most) = count_words(scene.voice), VOICE_WORDS if number else TITLE_VOICE_WORDS
        if spoken and not least <= spoken <= most:
            warnings.append(f"{label}: lời đọc có {spoken} từ, nên {least}–{most} từ")
        if not scene.keywords:
            warnings.append(f"{label}: chưa có từ khóa tìm ảnh")
        if scene.keywords_cut:
            warnings.append(
                f"{label}: dòng “Tìm:” quá dài, đã cắt bớt (tối đa {MAX_KEYWORDS_LENGTH} ký tự, {MAX_KEYWORDS} từ khóa)"
            )
        for word in banned_hits(f"{scene.text}\n{scene.voice}", banned_words):
            warnings.append(f"{label}: có từ cấm “{word}”")
    return Review(total, warnings)
