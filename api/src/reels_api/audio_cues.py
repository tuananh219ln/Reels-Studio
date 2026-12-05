"""When each phrase of a narration starts, measured on the finished MP3 (docs/decisions/2026-12-04-buildpc-sync.md).

VieNeu answers with the audio only, no times for its words, so a scene's hits (a feature appearing, a price counting)
are placed from the pauses in the file: FFmpeg's `silencedetect` finds where speech starts again after a pause, and the
narration is read as phrases (cut at , . ; : ! ?). When the pauses found are exactly one per phrase they give each
phrase's start; when they are not (a voice that does not pause at a comma, or pauses inside a phrase), the starts are
spread by the length of each phrase's text over the spoken seconds. Either way the answer is a list of seconds, one per
phrase, never longer or shorter than the phrases: a caller can always use it, and a failure to measure gives the
spread one.
"""

import logging
import re
import subprocess
from pathlib import Path

log = logging.getLogger(__name__)

NOISE = "-35dB"  # below this is silence
MIN_PAUSE = 0.18  # seconds of silence that count as a pause between phrases
PHRASE_END = re.compile(r"[,.;:!?…]+")
_SILENCE = re.compile(r"silence_(start|end):\s*(-?\d+(?:\.\d+)?)")


def phrases(text: str) -> list[str]:
    """The narration cut into phrases, empty pieces dropped."""
    return [piece.strip() for piece in PHRASE_END.split(text or "") if piece.strip()]


def speech_starts(silence_log: str, total: float) -> list[float]:
    """Seconds where speech starts, from `silencedetect`'s log: 0 (or the end of a leading silence), then the end of
    every pause that is not the file's tail."""
    pauses: list[tuple[float, float | None]] = []
    for kind, value in _SILENCE.findall(silence_log):
        if kind == "start":
            pauses.append((max(float(value), 0.0), None))
        elif pauses and pauses[-1][1] is None:
            pauses[-1] = (pauses[-1][0], float(value))
    starts = [0.0]
    for begin, end in pauses:
        if end is None or end >= total - 0.05:
            continue  # the silence that runs to the end of the file starts no phrase
        if begin <= 0.01:
            starts[0] = end  # a leading silence: the first phrase starts when it ends
        else:
            starts.append(end)
    return starts


def spread(texts: list[str], total: float, first: float = 0.0) -> list[float]:
    """One start per phrase, by the share of the characters before it, over the seconds from `first` to `total`."""
    weights = [max(len(t), 1) for t in texts]
    whole, span, before = sum(weights), max(total - first, 0.0), 0
    out = []
    for weight in weights:
        out.append(round(first + span * before / whole, 2))
        before += weight
    return out


def phrase_starts(text: str, total: float, starts: list[float] | None) -> list[float]:
    """One start second per phrase of `text`, the narration of `total` seconds; `starts` are the measured speech starts
    (`speech_starts`), None when the file could not be measured."""
    texts = phrases(text)
    if not texts:
        return []
    if starts and len(starts) == len(texts):
        return [round(s, 2) for s in starts]
    return spread(texts, total, starts[0] if starts else 0.0)


def measure(ffmpeg: str, path: Path, total: float) -> list[float] | None:
    """The speech starts of the audio file, or None when FFmpeg cannot be run on it."""
    try:
        result = subprocess.run(
            [ffmpeg, "-hide_banner", "-nostats", "-i", str(path), "-af", f"silencedetect=noise={NOISE}:d={MIN_PAUSE}"]
            + ["-f", "null", "-"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        log.warning("silencedetect could not run on %s", path, exc_info=True)
        return None
    if result.returncode != 0:
        return None
    return speech_starts(result.stderr, total)


def cues_of(ffmpeg: str, path: Path, text: str, total: float) -> list[float]:
    """The start second of each phrase of `text` read in the MP3 at `path`, measured, else spread."""
    return phrase_starts(text, total, measure(ffmpeg, path, total))
