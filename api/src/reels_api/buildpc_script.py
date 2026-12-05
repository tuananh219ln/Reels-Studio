"""Claude writes the narration of a "Săn Sale Build PC" episode (docs/decisions/2026-12-04-buildpc-claude.md).

The prompt's words are app data (prompts/buildpc_default.txt, the series handbook's formula and voice); the facts of
the episode that go into it, the scenes that need a narration and the answer's format are code, here, so an edited
prompt can never break the JSON the job depends on.

The job is the video's "script" job: one LLM call (asked once more when the answer is unusable, as every script is)
fills the narration of every scene, the caption, the hashtags and some title options. It changes nothing else: the
scenes' texts, photos and timing stay as the member left them, and the narration the template filled stays when the
call fails, so an episode always has a narration to build from.
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

from . import buildpc, hashtags
from .claude import ClaudeError, ScriptOutputError, _assemble, _strings, _text, _voice, fill_placeholders, json_object

log = logging.getLogger(__name__)

FACTS_PLACEHOLDER = "[Thông tin tập]"
MAX_VOICE_LENGTH = 1000  # the longest narration a scene takes (routes_videos.MAX_VOICE_LENGTH)
MAX_TOTAL_WORDS = 450  # a whole episode's narration: the handbook asks for 230–290, this only stops a runaway answer

# What each scene's narration does, in the handbook's eight beats (section 3). The ids are the scenes of
# buildpc.scene_plan; only the ones the video has are put in the prompt.
SCENE_ROLES = {
    "intro": "Hook 0–3 giây: nêu món và một con số gây tò mò (giá săn được hoặc tiền tiết kiệm). Một câu.",
    "question": "Nối với các món đã săn; ở tập 1 thì giới thiệu ý tưởng săn từng món, tích góp, tự ráp, 8 món 8 tập, ngân sách. 1–2 câu.",
    "parts": "Một câu nói bộ PC gồm những món nào, hôm nay săn món nào.",
    "title": "Tên tập, một câu ngắn: số tập và món.",
    "product": 'Giới thiệu món: "Lần này là … đến từ nhà …, …."',
    "refprice": "Giá tham khảo ở nơi khác, để neo giá.",
    "deal": "Giá săn được kèm bối cảnh: dịp sale, mã giảm để trên màn hình.",
    "features": "Lý do chọn theo nhu cầu của mình (nối với món đã mua) và đúng một điểm kỹ thuật được giải thích cơ chế 2–3 câu.",
    "fitfor": 'Điểm trừ hoặc lưu ý thật, rồi chốt "với mức giá này mình thấy khá ngon".',
    "progress": "Cập nhật tiến độ: x/8 món, đã chi, còn lại; hỏi tập sau săn món nào; kết bằng câu khẩu hiệu.",
    "wrapup": "Tổng kết cả bộ: tổng giá săn, tổng giá mua lẻ, số tiền tiết kiệm; hỏi mùa sau build bộ gì.",
}

OUTPUT_FORMAT = """\
ĐỊNH DẠNG ĐẦU RA (bắt buộc): chỉ trả về đúng một object JSON, không kèm chữ nào khác, không bọc trong ```.
Các trường:
- "voices": object, mỗi cảnh trong CÁC CẢNH có đúng một mục, khoá là id của cảnh, giá trị là lời đọc của cảnh đó: văn
  nói liền, không dấu *, không ngoặc vuông, không gạch đầu dòng, không xuống dòng. Mọi lời đọc cộng lại khoảng 230–290 từ.
- "caption": caption đăng kèm theo mẫu trong prompt.
- "hashtags": 4–5 hashtag (có dấu #).
- "titles": 3 tiêu đề thay thế cho video, mỗi tiêu đề dưới 60 ký tự, có con số."""


@cache
def default_prompt() -> str:
    return (Path(__file__).parent / "prompts" / "buildpc_default.txt").read_text(encoding="utf-8")


def _money(value: int) -> str:
    return buildpc.money(value)


def _said(value: int) -> str:
    """A price with the way to say it, so the narration and the screen agree: "2.700.000đ (đọc: hai củ bảy)"."""
    return f"{_money(value)} (đọc: {buildpc.spoken_price(value)})"


def facts(episode: dict) -> str:
    """The facts of the episode the narration is written from, one per line; what the member did not give is left out,
    so the prompt never asks the AI to fill a gap."""
    product = episode["product"]
    name = " ".join(p for p in (product["brand"], product["name"], product["variant"]) if p)
    series = episode.get("series")
    context = episode.get("context") or {}
    deal = episode["deal"]
    lines = []
    if series:
        lines.append(f"- Tập số: {episode['episode']}/{series['total']}")
    else:
        lines.append(f"- Tập số: {episode['episode']} (tập đứng một mình, không thuộc bộ PC nào)")
    lines.append(f"- Món: {episode['part']} – {name}")
    lines.append(f"- Giá săn được: {_said(deal['price'])}")
    lines.append("- Giá tham khảo ở nơi khác: " + ", ".join(_said(p) for p in episode["reference_prices"]))
    saving = max(episode["reference_prices"]) - deal["price"]
    lines.append(f"- Tiết kiệm so với giá tham khảo cao nhất: {_said(saving)}")
    if deal["saving_text"]:
        lines.append(f"- Dòng tiết kiệm trên màn hình: {deal['saving_text']}")
    if deal["tags"]:
        lines.append("- Thẻ của deal: " + ", ".join(deal["tags"]))
    if deal["note"]:
        lines.append(f"- Ghi chú về giá: {deal['note']}")
    lines.append(
        "- Tính năng nổi bật: " + "; ".join(f"{f['title']} ({f['sub']})" for f in episode["features"] if f["title"])
    )
    if episode["fit_for"]:
        lines.append("- Hợp với: " + ", ".join(episode["fit_for"]))
    for key, label in (
        ("reason", "Lý do mình chọn (nhu cầu)"),
        ("technical", "Một điểm kỹ thuật muốn giải thích kỹ"),
        ("drawback", "Nhược điểm hoặc lưu ý thật"),
    ):
        if episode.get(key):
            lines.append(f"- {label}: {episode[key]}")
    if episode["warning"]:
        lines.append(f"- Cảnh báo trên màn hình: {episode['warning']}")
    if context.get("name"):
        lines.append(f"- Bộ PC: {context['name']}")
    if context.get("platform"):
        lines.append(f"- Nền tảng: {context['platform']}")
    if context.get("purpose"):
        lines.append(f"- Nhu cầu chính: {context['purpose']}")
    if series and series.get("items"):
        hunted = [f"{c['label']} {_said(c['price'])}" for c in series["items"] if c["price"]]
        if hunted:
            lines.append("- Các món đã săn (kể cả món này): " + "; ".join(hunted))
        rest = [c["label"] for c in series["items"] if not c["price"]]
        lines.append("- Các món còn lại: " + (", ".join(rest) or "không còn"))
        if "budget" in series:
            left = series["budget"] - series["spent"]
            lines.append(f"- Ngân sách cả bộ: {_said(series['budget'])}; đã chi {_said(series['spent'])}")
            lines.append(f"- Còn lại: {_said(left)}" if left > 0 else "- Đã dùng hết hoặc vượt ngân sách của cả bộ")
        if series.get("reference_total"):
            lines.append(f"- Tổng giá tham khảo của cả 8 món: {_said(series['reference_total'])}")
    elif series and series["next"]:
        lines.append("- Gợi ý món tập sau: " + ", ".join(series["next"]))
    return "\n".join(lines)


def scene_list(episode: dict) -> str:
    return "\n".join(f"- {scene['id']}: {SCENE_ROLES[scene['id']]}" for scene in buildpc.scene_plan(episode))


def build_prompt(episode: dict, banned_words: list[str]) -> str:
    """The whole prompt: the handbook's words with the facts in them, the scenes, the group's banned words, then the
    fixed output format."""
    body = fill_placeholders(default_prompt(), [(FACTS_PLACEHOLDER, "Thông tin tập", facts(episode))])
    body = f"{body}\n\nCÁC CẢNH (mỗi cảnh một lời đọc, theo thứ tự):\n{scene_list(episode)}"
    return _assemble(body, banned_words, output_format=OUTPUT_FORMAT, texts="lời đọc và caption")


@dataclass(frozen=True)
class Written:
    voices: dict[str, str]
    caption: str = ""
    hashtags: list[str] = field(default_factory=list)
    titles: list[str] = field(default_factory=list)


def parse(raw: str, scene_ids: list[str]) -> Written:
    """The AI's JSON as a narration for every scene of the episode, or ScriptOutputError saying what is wrong."""
    data = json_object(raw)
    given = data.get("voices")
    if not isinstance(given, dict):
        raise ScriptOutputError('thiếu "voices"')
    voices = {}
    for scene_id in scene_ids:
        voice = _voice(given.get(scene_id))
        if not voice:
            raise ScriptOutputError(f'thiếu lời đọc của cảnh "{scene_id}"')
        if len(voice) > MAX_VOICE_LENGTH:
            raise ScriptOutputError(f'lời đọc của cảnh "{scene_id}" dài quá {MAX_VOICE_LENGTH} ký tự')
        if "[" in voice or "]" in voice:
            raise ScriptOutputError(f'lời đọc của cảnh "{scene_id}" còn chỗ trống trong ngoặc vuông')
        voices[scene_id] = voice
    if sum(len(voice.split()) for voice in voices.values()) > MAX_TOTAL_WORDS:
        raise ScriptOutputError(f"lời đọc dài quá {MAX_TOTAL_WORDS} từ")
    caption, caption_tags = hashtags.split_trailing(_text(data.get("caption")))
    return Written(
        voices=voices,
        caption=caption,
        hashtags=hashtags.merge(_strings(data.get("hashtags")), caption_tags),
        titles=[title[:60] for title in _strings(data.get("titles"))[:3]],
    )


def generate(
    episode: dict,
    banned_words: list[str],
    label: str,
    on_call: Callable[[], None],
    call: Callable[[str, str], str],
) -> Written:
    """Ask once more when the answer is unusable, then give up with the raw answer as the detail (as a script does)."""
    prompt = build_prompt(episode, banned_words)
    scene_ids = [scene["id"] for scene in buildpc.scene_plan(episode)]
    problem = None
    for attempt in (1, 2):
        raw = call(prompt, label)
        on_call()
        try:
            return parse(raw, scene_ids)
        except ScriptOutputError as err:
            log.warning("LLM answer unusable for %s (attempt %d): %s\n%s", label, attempt, err, raw[:4000])
            problem = err
    raise ClaudeError(
        f"AI trả lời đọc không đúng định dạng ({problem}), đã thử lại 1 lần",
        f"Câu trả lời thô:\n{raw[:8000]}",
    )
