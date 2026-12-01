"""The program behind "Whisper" in "Clone video" (docs/decisions/2026-12-01-clone-whisper.md), on a member's computer.

Chrome starts it through Native Messaging for one video (install-whisper-host.ps1 registers it, for the team's
extension only): it reads {"url"} from stdin, downloads the sound of that Facebook video into a temporary folder, has
the Whisper installed there write the words down, answers {"language", "caption", "segments", "report"} or
{"error", "detail"} on stdout and exits. The folder, with the sound in it, is deleted before the answer is sent.

    python whisper_host.py <Whisper folder> <model>

It runs with that folder's Python (openai-whisper, torch and yt-dlp installed there), never on the server.
"""

import json
import re
import struct
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

MAX_MESSAGE_BYTES = 64 * 1024
MAX_URL_LENGTH = 500
MAX_VIDEO_SECONDS = 600
TRANSCRIBE_TIMEOUT_SECONDS = 15 * 60
# The api's limits (routes_competitors.TranscriptBody).
MAX_SEGMENTS = 500
MAX_SEGMENT_LENGTH = 2000
MAX_CAPTION_LENGTH = 5000
MAX_REPORT_LENGTH = 100_000  # routes_competitors.DraftBody.transcript
# A list number as it is said: "1," "2." "10)".
SPOKEN_NUMBER = re.compile(r"\d{1,2}[.,)]")
LANGUAGES = {
    "vi": "Tiếng Việt",
    "en": "Tiếng Anh",
    "zh": "Tiếng Trung",
    "ja": "Tiếng Nhật",
    "ko": "Tiếng Hàn",
    "th": "Tiếng Thái",
    "id": "Tiếng Indonesia",
    "es": "Tiếng Tây Ban Nha",
    "pt": "Tiếng Bồ Đào Nha",
    "fr": "Tiếng Pháp",
    "de": "Tiếng Đức",
    "ru": "Tiếng Nga",
    "hi": "Tiếng Hindi",
}


class Failed(Exception):
    """`code` is what the page turns into a message; `detail` is diagnostic."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(code)
        self.code = code
        self.detail = detail


def is_facebook_link(url: object) -> bool:
    if not isinstance(url, str) or len(url) > MAX_URL_LENGTH:
        return False
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    return parts.scheme == "https" and parts.netloc == "www.facebook.com"


def download_sound(url: str, folder: Path) -> tuple[Path, dict]:
    """The video's sound as a file in `folder`, and what its page says of it (title, caption as posted, views…)."""
    import yt_dlp  # the Whisper folder's, imported late so the protocol can be tested without it

    options = {
        "format": "bestaudio/best",
        "outtmpl": str(folder / "sound.%(ext)s"),
        "noplaylist": True,
        "socket_timeout": 30,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "logtostderr": True,
    }
    try:
        with yt_dlp.YoutubeDL(options) as tool:
            info = tool.extract_info(url, download=False)
            if (info.get("duration") or 0) > MAX_VIDEO_SECONDS:
                raise Failed("too_long")
            tool.process_ie_result(info, download=True)
    except yt_dlp.utils.DownloadError as err:
        raise Failed("download", str(err)) from None
    files = [path for path in folder.glob("sound.*") if path.suffix not in (".part", ".ytdl")]
    if not files:
        raise Failed("download", "no file")
    return files[0], info


def transcribe(sound: Path, whisper_folder: Path, model: str) -> dict:
    """What openai-whisper writes for the file, as its JSON: {"language", "segments": [{"text", ...}], ...}."""
    import torch

    command = [
        sys.executable, "-m", "whisper", str(sound),
        "--model", model,
        "--model_dir", str(whisper_folder / "models"),
        "--device", "cuda" if torch.cuda.is_available() else "cpu",
        "--output_format", "json",
        "--word_timestamps", "True",
        "--output_dir", str(sound.parent),
    ]  # fmt: skip
    try:
        done = subprocess.run(
            command,
            # Not the folder holding the download: Python reads modules from the folder it runs in.
            cwd=Path(__file__).resolve().parent,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=TRANSCRIBE_TIMEOUT_SECONDS,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired:
        raise Failed("transcribe", "timeout") from None
    result = sound.with_suffix(".json")
    # whisper exits with 0 even when it skips a file, so the result file is what counts.
    if not result.is_file():
        raise Failed("transcribe", done.stderr.decode("utf-8", "replace"))
    return json.loads(result.read_text(encoding="utf-8"))


def clock(seconds: float) -> str:
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes:02}:{seconds:02}"


def moment(seconds: float) -> str:
    """A time to a tenth of a second, as the timed lines write it."""
    whole, tenth = divmod(round(float(seconds) * 10), 10)
    return f"{clock(whole)}.{tenth}"


def sentences(segments: list[dict]) -> list[dict]:
    """{"text", "start", "end"} a sentence, or an item of a list said aloud ("…, 1, giảm viêm, 2, …"), each timed from
    its first word to its last, so that no silence is counted in. Whisper's own segments may run for many sentences; one
    without its words' times is kept whole."""
    lines: list[dict] = []
    words: list[dict] = []
    item = 1  # the list number that would start the next item

    def close() -> None:
        text = "".join(str(word["word"]) for word in words).strip()
        if text:
            lines.append({"text": text, "start": words[0]["start"], "end": words[-1]["end"]})
        words.clear()

    for segment in segments:
        timed = segment.get("words")
        if not timed:
            close()
            text = str(segment.get("text") or "").strip()
            if text:
                lines.append({"text": text, "start": segment.get("start") or 0, "end": segment.get("end") or 0})
            continue
        for word in timed:
            said = str(word.get("word") or "").strip()
            if SPOKEN_NUMBER.fullmatch(said) and int(said[:-1]) == item:
                close()
                item += 1
                words.append(word)
                continue
            words.append(word)
            # A number's own comma or stop does not end its item.
            if said.endswith((".", "!", "?", "…")) and not SPOKEN_NUMBER.fullmatch(said):
                close()
    close()
    return lines


def report(url: str, info: dict, language: str, segments: list[dict]) -> str:
    """The transcript as one text, laid out as the team's own Whisper tool writes its result file, to read or to hand
    to an assistant: the video's details, its caption, the words, and the words with their times."""
    lines = [f"Link: {url}", f"Tiêu đề: {info.get('title') or '(Không đọc được tiêu đề)'}"]
    channel = info.get("channel") or info.get("uploader")
    if channel:
        lines.append(f"Kênh: {channel}")
    if info.get("duration"):
        lines.append(f"Thời lượng: {clock(info['duration'])}")
    if info.get("view_count") is not None:
        lines.append("Lượt xem: " + f"{info['view_count']:,}".replace(",", "."))
    if language:
        lines.append(f"Ngôn ngữ: {LANGUAGES.get(language, language)}")
    caption = str(info.get("description") or info.get("title") or "").strip()
    spoken = [segment["text"] for segment in segments] or ["(Không nghe thấy lời nói)"]
    timed = [f"[{moment(one['start'])} - {moment(one['end'])}] {one['text']}" for one in segments] or spoken
    lines += ["", "===== CAPTION =====", caption or "(Không đọc được caption)"]
    lines += ["", "===== LỜI ĐỌC =====", *spoken]
    lines += ["", "===== LỜI ĐỌC THEO MỐC THỜI GIAN =====", *timed]
    return "\n".join(lines) + "\n"


def answer(message: object, whisper_folder: Path, model: str) -> dict:
    url = message.get("url") if isinstance(message, dict) else None
    if not is_facebook_link(url):
        return {"error": "bad_link"}
    temporary = whisper_folder / "tmp"
    temporary.mkdir(exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=temporary, ignore_cleanup_errors=True) as folder:
            sound, info = download_sound(url, Path(folder))
            written = transcribe(sound, whisper_folder, model)
    except Failed as err:
        return {"error": err.code, "detail": err.detail[-500:]}
    except Exception as err:  # the page must get an answer, whatever broke
        return {"error": "transcribe", "detail": str(err)[-500:]}
    language = str(written.get("language") or "")
    segments = [
        {**line, "text": line["text"][:MAX_SEGMENT_LENGTH]} for line in sentences(written.get("segments") or [])
    ][:MAX_SEGMENTS]
    return {
        "language": language,
        "caption": str(info.get("description") or "")[:MAX_CAPTION_LENGTH],
        "segments": [segment["text"] for segment in segments],
        "report": report(url, info, language, segments)[:MAX_REPORT_LENGTH],
    }


def read_message(stream) -> object:
    """Native Messaging: four bytes of length in this computer's byte order, then that much JSON; None when there is
    none to read."""
    head = stream.read(4)
    if len(head) < 4:
        return None
    (length,) = struct.unpack("=I", head)
    if length > MAX_MESSAGE_BYTES:
        return None
    try:
        return json.loads(stream.read(length).decode("utf-8"))
    except ValueError:
        return None


def write_message(stream, message: dict) -> None:
    data = json.dumps(message, ensure_ascii=False).encode("utf-8")
    stream.write(struct.pack("=I", len(data)) + data)
    stream.flush()


def main() -> None:
    whisper_folder, model = Path(sys.argv[1]), sys.argv[2]
    out = sys.stdout.buffer
    # Only the answer may reach stdout: anything a library prints would break the protocol.
    sys.stdout = sys.stderr
    message = read_message(sys.stdin.buffer)
    if message is not None:
        write_message(out, answer(message, whisper_folder, model))


if __name__ == "__main__":
    main()
