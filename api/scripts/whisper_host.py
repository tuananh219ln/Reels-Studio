"""The program behind "Whisper" in "Clone video" (docs/decisions/2026-12-01-clone-whisper.md), on a member's computer.

Chrome starts it through Native Messaging for one video (install-whisper-host.ps1 registers it, for the team's
extension only): it reads {"url"} from stdin, downloads the sound of that Facebook video into a temporary folder, has
the Whisper installed there write the words down, answers {"language", "segments"} or {"error", "detail"} on stdout
and exits. The folder, with the sound in it, is deleted before the answer is sent.

    python whisper_host.py <Whisper folder> <model>

It runs with that folder's Python (openai-whisper, torch and yt-dlp installed there), never on the server.
"""

import json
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


def download_sound(url: str, folder: Path) -> Path:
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
    return files[0]


def transcribe(sound: Path, whisper_folder: Path, model: str) -> dict:
    """What openai-whisper writes for the file, as its JSON: {"language", "segments": [{"text", ...}], ...}."""
    import torch

    command = [
        sys.executable, "-m", "whisper", str(sound),
        "--model", model,
        "--model_dir", str(whisper_folder / "models"),
        "--device", "cuda" if torch.cuda.is_available() else "cpu",
        "--output_format", "json",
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


def answer(message: object, whisper_folder: Path, model: str) -> dict:
    url = message.get("url") if isinstance(message, dict) else None
    if not is_facebook_link(url):
        return {"error": "bad_link"}
    temporary = whisper_folder / "tmp"
    temporary.mkdir(exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=temporary, ignore_cleanup_errors=True) as folder:
            written = transcribe(download_sound(url, Path(folder)), whisper_folder, model)
    except Failed as err:
        return {"error": err.code, "detail": err.detail[-500:]}
    except Exception as err:  # the page must get an answer, whatever broke
        return {"error": "transcribe", "detail": str(err)[-500:]}
    texts = [str(segment.get("text") or "").strip() for segment in written.get("segments") or []]
    return {
        "language": str(written.get("language") or ""),
        "segments": [text[:MAX_SEGMENT_LENGTH] for text in texts if text][:MAX_SEGMENTS],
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
