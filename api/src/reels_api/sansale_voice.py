"""The voice and the music of a "Săn Sale" video (docs/decisions/2026-12-07-sansale-voice-music.md).

Each scene of the episode may be read: the hook, the product, the price, every "Tính năng" scene, "Hợp với ai" and the
closing one. A line is read from `episode.voice.lines[key]` (what the person typed to be *said*: numbers and English names
spelled as they are spoken) and, when that is empty, from the caption itself. The narration is made with the same functions
as a scene video's (`jobs._narrate_with_keys`: the team's keys in order, the usage counted), one MP3 per line, kept in
`videos.sansale["voice_made"]` with the signature of what it was made from, so editing one line makes only that line again.

The scene lasts as long as its sound: `max(its own length, the audio + 0.4 s)`; with no voice every scene keeps its fixed
length and the video is the one it was before voices existed (`timeline`). `render_inputs` turns the made lines into what the
template reads (`timing`, `voiceClips`, `music`), with the music prepared for the video's length and the level it is
lowered to under the voice.
"""

import logging
import math
import re
import subprocess
from pathlib import Path

from sqlalchemy.orm import Session as DbSession

from reels_render.errors import FFmpegError
from reels_render.ffmpeg import audio_seconds, find_tools

from . import sansale_intro, tts, video_options
from .buildpc import SPOKEN_DIGITS
from .models import Video
from .storage import DirectoryStorage

log = logging.getLogger(__name__)

FPS = 30
DEFAULT_VOICE = "vieneu:Trí Phương"  # the series' voice: a Northern male voice (VieNeu)
TAIL_SECONDS = 0.4  # silence kept after a line before its scene ends
LEAD_FRAMES = 3  # a line starts this long after its scene starts
VOICE_LUFS = -16.0  # every line is brought to this level, so two services sound alike
DUCK_BELOW_VOICE = 19.0  # dB: under a line the music is this far below the voice
SFX_DUCK = 0.668  # -3.5 dB: the effects under a line
FADE_OUT_FRAMES = 24  # the music's end, 0.8 s
LOOP_CROSSFADE = 1.5  # seconds the music's end and its restart overlap
BEAT_FILE, BEAT_VOLUME = "beat.wav", 0.6  # the template's own music when none is chosen

# The scenes in order and what a scene lasts without a voice (frames; episodes.ts holds the same numbers).
HOOK, PRODUCT, PRICE, OUTRO = 77, 103, 120, 150
# A review's last 150 frames are two scenes with a voice line each: the verdict (pros, cons, "hợp với", score) and the closing
# call to action (docs/decisions/2026-12-08-review-verdict-scene.md). Together they are OUTRO, so a review with no voice is as long as before.
VERDICT, CTA = 118, 32
FEATURE, FEATURE_LONG, FIT = 96, 120, 90
LABELS = {
    "hook": "Hook",
    "product": "Sản phẩm",
    "price": "Giá",
    "fit": "Hợp với ai",
    "verdict": "Đánh giá",
    "outro": "Kết",
}
MAX_LINE = 400
# The first word of a line is said a little after its start and the last a little before its end: the silence at each end is
# cut off the span the words are spread over.
SILENCE_DB, SILENCE_MIN = -35, 0.06


class VoiceError(Exception):
    def __init__(self, message: str, detail: str = ""):
        super().__init__(message)
        self.message, self.detail = message, detail


def feature_key(episode: dict, index: int) -> str:
    """The line of the feature at `index`: by its id, so it stays with it when moved; by number for one without."""
    item = episode["features"][index]
    return f"f:{item['id']}" if item.get("id") else f"f{index + 1}"


# ---- what is said ----


def is_review(episode: dict) -> bool:
    return episode.get("series") == "review"


def _spoken_score(score: float) -> str:
    whole, half = divmod(round(score * 2), 2)
    words = "mười" if whole == 10 else SPOKEN_DIGITS[whole]
    return f"{words} rưỡi" if half else words


def verdict_text(episode: dict) -> str:
    """What the verdict scene says when nothing was typed for it: the pros, the cons, who it suits and the score, as spoken."""
    review = episode.get("review") or {}
    parts = []
    for lead, items in (("Ưu điểm", review.get("pros")), ("Nhược điểm", review.get("cons"))):
        if items := [item.strip() for item in items or [] if item.strip()]:
            if lead == "Nhược điểm":  # a con says how much it matters when that was set
                levels = review.get("conLevels") or []
                items = [
                    f"{item}, mức {levels[i]}" if i < len(levels) and levels[i] else item
                    for i, item in enumerate(items)
                ]
            parts.append(f"{lead}: {', '.join(items)}.")
    if fit := [item.strip() for item in review.get("fit") or [] if item.strip()]:
        parts.append(f"Hợp với {', '.join(fit)}.")
    if not_fit := [item.strip() for item in review.get("notFit") or [] if item.strip()]:
        parts.append(f"Không hợp với {', '.join(not_fit)}.")
    if review.get("score") is not None:
        parts.append(f"Mình chấm {_spoken_score(review['score'])} trên mười.")
    return " ".join(parts)


def captions_of(episode: dict) -> dict[str, str]:
    """The caption of every scene that can have one, by line key, in the video's order (empty when it has none)."""
    captions = episode.get("captions") or ["", "", "", ""]
    found = {key: episode["intro"]["captions"][key] for key in sansale_intro.keys(episode)}
    found |= {"hook": captions[0], "product": captions[1], "price": captions[2]}
    for index, item in enumerate(episode.get("features") or []):
        found[feature_key(episode, index)] = item["caption"]
    fit = episode.get("fit")
    found["fit"] = fit["caption"] if fit and fit.get("tags") else ""
    if is_review(episode):
        found["verdict"] = ""  # the screen shows the verdict, so it has no subtitle
    found["outro"] = captions[3]
    return found


def lines_of(episode: dict) -> list[dict]:
    """The lines to read, in order: `key`, `label`, `caption` and `text` (what is said: the typed voice line, else the
    caption). A scene with no text says nothing and is left out."""
    typed = (episode.get("voice") or {}).get("lines") or {}
    labels = LABELS | sansale_intro.LABELS
    for index in range(len(episode.get("features") or [])):
        labels[feature_key(episode, index)] = f"Tính năng {index + 1}"
    found = []
    for key, caption in captions_of(episode).items():
        caption = caption.strip()
        text = (typed.get(key) or "").strip() or caption or (verdict_text(episode) if key == "verdict" else "")
        if text:
            found.append({"key": key, "label": labels[key], "caption": caption, "text": text})
    return found


def voice_on(episode: dict) -> bool:
    return bool((episode.get("voice") or {}).get("on"))


def chosen_voice(video: Video) -> str:
    """The video's voice when one was chosen, else the series' voice."""
    return video_options.effective(video)["voice_id"] or DEFAULT_VOICE


def sound_state(video: Video) -> dict | None:
    """What of the video's own settings changes its sound, for the fingerprint (`sansale.signature`): the voice and its speed
    when it is read, and the chosen music with its level and start. None for a video with neither."""
    state: dict = {}
    if voice_on(video.sansale["episode"]):
        state["voice"] = [chosen_voice(video), video_options.voice_speed(video)]
    if video.music_key:
        state["music"] = [video.music_key, video.music_volume, video.music_start or 0]
    return state or None


def page_state(video: Video, episode: dict) -> dict:
    """What the page shows of the voice: the lines (each with what it says, what was made for it and whether that is still
    current), the voice and its speed, the real length, and what making the missing lines will use."""
    made_lines = []
    for line in lines_of(episode):
        made = fresh(video, line)
        made_lines.append(
            {
                **line,
                "typed": ((episode.get("voice") or {}).get("lines") or {}).get(line["key"], ""),
                "made": {"seconds": made["seconds"], "voice": made["voice"], "fallback": made["fallback"]}
                if made
                else None,
            }
        )
    length, complete = seconds(video, episode)
    return {
        "on": voice_on(episode),
        "voice_id": chosen_voice(video),
        "default_voice": DEFAULT_VOICE,
        "speed": video_options.voice_speed(video),
        "lines": made_lines,
        "seconds": length,
        "complete": complete,
        "cost": cost(video, episode),
    }


def made_state(video: Video) -> dict:
    return (video.sansale or {}).get("voice_made") or {}


def signature_of(video: Video, text: str) -> str:
    return tts.voice_signature(text, chosen_voice(video), video_options.voice_speed(video))


def fresh(video: Video, line: dict) -> dict | None:
    """What was made for the line when it is still what the line, the voice and the speed say now."""
    made = made_state(video).get(line["key"])
    if made and made.get("sig") == signature_of(video, line["text"]):
        return made
    return None


def lines_to_make(video: Video, episode: dict) -> list[dict]:
    return [line for line in lines_of(episode) if fresh(video, line) is None]


def cost(video: Video, episode: dict) -> dict:
    """What making the missing lines will use, said in the service's own terms before it is spent."""
    todo = lines_to_make(video, episode)
    characters = sum(len(tts.spoken_text(line["text"])) for line in todo)
    voice = chosen_voice(video)
    service = tts.service_name(voice)
    if tts.key_name(voice) == "elevenlabs":
        note = f"{characters} ký tự ElevenLabs" if characters else "Không tốn ký tự ElevenLabs"
    elif tts.is_vieneu(voice):
        note = "VieNeu: không tính ký tự (theo cách tool đang tính)" if characters else "Không cần tạo thêm giọng"
    else:
        note = f"{characters} ký tự {service}" if characters else "Không cần tạo thêm giọng"
    return {"lines": len(todo), "characters": characters, "service": service, "note": note}


# ---- how long ----


def frames_for(minimum: int, audio_seconds_: float | None) -> int:
    if audio_seconds_ is None:
        return minimum
    return max(minimum, math.ceil((audio_seconds_ + TAIL_SECONDS) * FPS))


def timeline(episode: dict, spoken: dict[str, float] | None = None) -> dict:
    """The frames of every scene: `intro` (one entry per beat before the hook: `key`, `frames`; empty for most), `hook`, `product`, `price`, `extras` (one entry per scene after the price: `kind`, and
    `index` for a feature, `frames`) and `outro`, plus `total`. `spoken` is the seconds of audio by line key; a scene with
    none keeps its own length, so without it the video is as long as it was before there were voices."""
    spoken = spoken or {}
    extras = []
    for index, item in enumerate(episode.get("features") or []):
        own = FEATURE_LONG if item.get("star") or len(item["caption"].split()) > 12 else FEATURE
        said = spoken.get(feature_key(episode, index))
        extras.append({"kind": "feature", "index": index, "frames": frames_for(own, said)})
    fit = episode.get("fit")
    if fit and fit.get("tags"):
        extras.append({"kind": "fit", "frames": frames_for(FIT, spoken.get("fit"))})
    found = {
        "intro": [
            {"key": key, "frames": frames_for(sansale_intro.FRAMES[key], spoken.get(key))}
            for key in sansale_intro.keys(episode)
        ],
        "hook": frames_for(HOOK, spoken.get("hook")),
        "product": frames_for(PRODUCT, spoken.get("product")),
        "price": frames_for(PRICE, spoken.get("price")),
        "extras": extras,
        "outro": frames_for(CTA if is_review(episode) else OUTRO, spoken.get("outro")),
    }
    if is_review(episode):
        found["verdict"] = frames_for(VERDICT, spoken.get("verdict"))
    found["total"] = found["hook"] + found["product"] + found["price"] + found["outro"] + found.get("verdict", 0)
    found["total"] += sum(item["frames"] for item in extras + found["intro"])
    return found


def spoken_seconds(video: Video, episode: dict) -> dict[str, float] | None:
    """Seconds of the audio already made for each line that is read, or None when the video is not read. A line not made
    yet (or out of date) has no entry: its scene keeps its own length until it is made."""
    if not voice_on(episode):
        return None
    return {
        line["key"]: made["seconds"]
        for line in lines_of(episode)
        if (made := fresh(video, line)) and made.get("seconds")
    }


def seconds(video: Video, episode: dict) -> tuple[float, bool]:
    """The video's length in seconds and whether every line it reads is made (so the number is the real one)."""
    spoken = spoken_seconds(video, episode)
    total = timeline(episode, spoken)["total"] / FPS
    complete = spoken is None or len(spoken) == len(lines_of(episode))
    return round(total, 1), complete


# ---- making the lines ----


def _words_of(text: str) -> list[str]:
    return text.split()


def speech_span(path: Path, length: float) -> tuple[float, float]:
    """Where the sound starts and ends in the file (the silence at both ends cut off); the whole file when it cannot be told."""
    done = subprocess.run(
        [
            find_tools().ffmpeg,
            "-hide_banner",
            "-nostats",
            "-nostdin",
            "-i",
            str(path),
            "-af",
            f"silencedetect=noise={SILENCE_DB}dB:d={SILENCE_MIN}",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", done.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*(-?[\d.]+)", done.stderr)]
    begin, end = 0.0, length
    if starts and starts[0] <= 0.05 and ends:
        begin = max(0.0, ends[0])
    if starts and len(starts) > len(ends) and starts[-1] > begin:
        end = min(length, starts[-1])
    return (begin, end) if end - begin > 0.2 else (0.0, length)


def estimated_words(text: str, begin: float, end: float) -> list[dict]:
    """The words of `text` spread over the span the voice is heard in, longer words and the ones before a comma or a full
    stop taking more of it: the services that give no timings (VieNeu, Gemini, Google) are timed this way."""
    words = _words_of(text)
    if not words:
        return []
    weights = []
    for word in words:
        weight = len(word.strip(".,;:!?…")) + 1.5
        if word[-1:] in ",;:":
            weight += 2.5
        elif word[-1:] in ".!?…":
            weight += 4
        weights.append(weight)
    unit = (end - begin) / sum(weights)
    found, at = [], begin
    for word, weight in zip(words, weights, strict=True):
        found.append({"text": word, "start": round(at, 3), "end": round(at + weight * unit, 3)})
        at += weight * unit
    return found


def caption_times(words: list[dict], caption: str) -> list[list[float]]:
    """[start, end] seconds of each word of the caption, from the words of what is said: the caption's words take their
    place in the spoken ones by position (the two texts are the same words when nothing was respelled for the voice, and
    close to it when a number is said in more words than it is written)."""
    shown = _words_of(caption)
    if not shown or not words:
        return []
    count, total = len(shown), len(words)

    def at(position: float) -> float:
        position = min(max(position, 0.0), float(total))
        index = min(int(position), total - 1)
        word = words[index]
        return word["start"] + (position - index) * (word["end"] - word["start"])

    return [[round(at(i * total / count), 3), round(at((i + 1) * total / count), 3)] for i in range(count)]


def _narrate(db: DbSession, video: Video, text: str, failed: set[str]) -> tuple[bytes, str, list[dict]]:
    """The audio of `text`, the voice that read it and the words' seconds when the service gave them. A chosen voice that
    fails (ElevenLabs out of characters or down) is replaced by the series' voice."""
    from .jobs import _narrate_with_keys  # jobs.py imports this module's caller, so it is read here

    voice = chosen_voice(video)
    words: list[dict] = []
    try:
        return _narrate_with_keys(db, video, text, voice, failed, words), voice, words
    except tts.TtsError as err:
        if voice == DEFAULT_VOICE:
            raise
        log.warning("Sansale video %s: %s cannot read (%s), using %s", video.id, voice, err.message, DEFAULT_VOICE)
    # The fallback is asked in the series' voice at the video's speed; the failed service's key list is left alone.
    words = []
    return _narrate_with_keys(db, video, text, DEFAULT_VOICE, failed, words), DEFAULT_VOICE, words


def make(db: DbSession, video: Video, storage: DirectoryStorage, only: set[str] | None = None) -> int:
    """Makes the lines that have no audio for what they say now (or only those named), each committed at once so a
    retry pays only for what is still missing. Returns how many were made."""
    from .videos import new_key  # videos.py reads this module for the page's state, so it is imported here

    episode = video.sansale["episode"]
    failed: set[str] = set()
    made = 0
    for line in lines_to_make(video, episode):
        if only is not None and line["key"] not in only:
            continue
        try:
            data, used, words = _narrate(db, video, line["text"], failed)
        except tts.TtsError as err:
            raise VoiceError(f"{line['label']}: {err.message}", err.detail) from None
        key = new_key(video.id, f"sansale-voice-{_in_file(line['key'])}", "mp3")
        storage.save_bytes(key, data)
        try:
            length = audio_seconds(find_tools().ffprobe, storage.path(key))
        except FFmpegError:
            length = None
        if not length:
            storage.delete(key)
            raise VoiceError(f"{line['label']}: {tts.service_name(used)} trả file lời đọc không đọc được, thử lại sau")
        if not words:
            begin, end = speech_span(storage.path(key), length)
            words = estimated_words(line["text"], begin, end)
        state = dict(video.sansale.get("voice_made") or {})
        old = state.get(line["key"])
        state[line["key"]] = {
            "file": key,
            "sig": signature_of(video, line["text"]),
            "seconds": round(length, 3),
            "words": words,
            "voice": used,
            "fallback": used != chosen_voice(video),
        }
        video.sansale = {**video.sansale, "voice_made": state}  # a new object, so the JSONB column is seen as changed
        db.commit()
        if old and old.get("file") != key:
            storage.delete(old["file"])
        made += 1
        log.info("Sansale voice for video %s %s: %.1fs by %s", video.id, line["key"], length, used)
    return made


def used_fallback(video: Video, episode: dict) -> list[dict]:
    """The lines read by the series' voice because the video's own voice failed."""
    return [line for line in lines_of(episode) if (made := fresh(video, line)) and made.get("fallback")]


# ---- the render's inputs ----


def _run(argv: list[str], what: str) -> str:
    done = subprocess.run(
        argv,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        check=False,
        stdin=subprocess.DEVNULL,
    )
    if done.returncode:
        raise VoiceError(f"{what} lỗi", done.stderr[-2000:])
    return done.stderr


def loudness(path: Path) -> float | None:
    """The integrated loudness (LUFS) of a sound, None when it is too short or quiet to measure."""
    log_ = subprocess.run(
        [
            find_tools().ffmpeg,
            "-hide_banner",
            "-nostats",
            "-nostdin",
            "-i",
            str(path),
            "-af",
            "ebur128",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        check=False,
    ).stderr
    found = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", log_)
    value = float(found[-1]) if found else None
    return value if value is not None and value > -70 else None


def leveled(source: Path, target: Path) -> float:
    """The line as a WAV brought to VOICE_LUFS (a gain, then a limiter under it), and the loudness it ends at."""
    heard = loudness(source)
    gain = 0.0 if heard is None else max(-12.0, min(12.0, VOICE_LUFS - heard))
    _run(
        [
            find_tools().ffmpeg,
            "-v",
            "error",
            "-y",
            "-i",
            str(source),
            "-af",
            f"volume={gain:.2f}dB,alimiter=limit=0.9",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(target),
        ],
        "Chuẩn hoá giọng đọc",
    )
    return VOICE_LUFS if heard is None else heard + gain


def prepared_music(source: Path, start: float, length: float, target: Path) -> Path:
    """The chosen music as a WAV exactly `length` seconds long from `start`: it plays on when it is long enough, else it
    comes round again with its end and its start overlapped (an equal-power crossfade), so the join does not jump; brought
    to the same level whatever the file."""
    find = find_tools()
    total = audio_seconds(find.ffprobe, source) or 0.0
    usable = max(1.0, total - max(0.0, start))
    cross = min(LOOP_CROSSFADE, usable / 3)
    rounds = 1 if usable >= length else math.ceil((length - usable) / (usable - cross)) + 1
    inputs: list[str] = []
    filters = []
    for number in range(rounds):
        inputs += ["-ss", f"{start:.3f}", "-i", str(source)]
        filters.append(f"[{number}:a]aresample=44100,aformat=channel_layouts=stereo[a{number}]")
    chain = "a0"
    for number in range(1, rounds):
        filters.append(f"[{chain}][a{number}]acrossfade=d={cross:.3f}:c1=qsin:c2=qsin[x{number}]")
        chain = f"x{number}"
    filters.append(f"[{chain}]atrim=0:{length:.3f},asetpts=N/SR,loudnorm=I=-16:TP=-2:LRA=11[out]")
    _run(
        [
            find.ffmpeg,
            "-v",
            "error",
            "-y",
            *inputs,
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[out]",
            "-ar",
            "44100",
            str(target),
        ],
        "Chuẩn bị nhạc nền",
    )
    return target


def made_files(video: Video, storage: DirectoryStorage) -> dict[str, dict]:
    """The audio of every line that is read, as `render_inputs` takes it: the file, its seconds and its words. A line with no
    current audio stops the render with what to do."""
    episode = video.sansale["episode"]
    found = {}
    for line in lines_of(episode):
        item = fresh(video, line)
        if item is None:
            raise VoiceError(f"{line['label']}: lời đọc chưa tạo", "Tạo giọng đọc rồi render lại")
        if not storage.exists(item["file"]):
            raise VoiceError(f"{line['label']}: không thấy file giọng đọc", "Tạo lại giọng đọc rồi render lại")
        found[line["key"]] = {"path": storage.path(item["file"]), "seconds": item["seconds"], "words": item["words"]}
    return found


def music_file(video: Video, storage: DirectoryStorage) -> Path | None:
    if not video.music_key:
        return None
    if not storage.exists(video.music_key):
        raise VoiceError("File nhạc không đọc được", "Không thấy file nhạc trong storage, hãy chọn nhạc lại")
    return storage.path(video.music_key)


def render_inputs(
    episode: dict,
    made: dict[str, dict] | None,
    music: Path | None,
    music_volume: float,
    music_start: float,
    public: Path,
    job_id: int,
) -> tuple[dict, list[Path]]:
    """What the template reads of the sound, and the files written into its public folder for it (removed after the render):
    `timing` (the frames of every scene), `voiceClips` (each line: its file, the frame it starts at and its words' seconds)
    and `music` (the file, its level and the level under a line). `made` is `made_files` (None: not read), `music_volume` is
    0–1. Empty for a video with no voice and no chosen music: the template renders as it did before there was any."""
    if made is None and music is None:
        return {}, []
    written: list[Path] = []
    props: dict = {}
    voice_level = None
    spoken = {key: item["seconds"] for key, item in (made or {}).items()}
    plan = timeline(episode, spoken)
    if made is not None:
        starts = _starts(episode, plan)
        # The template knows a feature's line by its number.
        shown = {feature_key(episode, n): f"f{n + 1}" for n in range(len(episode.get("features") or []))}
        levels, clips = [], []
        for line in lines_of(episode):
            item = made[line["key"]]
            name = f"voice-job-{job_id}-{_in_file(line['key'])}.wav"
            levels.append(leveled(item["path"], public / name))
            written.append(public / name)
            clips.append(
                {
                    "key": shown.get(line["key"], line["key"]),
                    "file": name,
                    "from": starts[line["key"]] + LEAD_FRAMES,
                    "frames": math.ceil(item["seconds"] * FPS),
                    "caption": line["caption"],
                    "times": caption_times(item["words"], line["caption"]),
                }
            )
        voice_level = sum(levels) / len(levels) if levels else None
        props["timing"] = {
            "hook": plan["hook"],
            "product": plan["product"],
            "price": plan["price"],
            "extras": [item["frames"] for item in plan["extras"]],
            "outro": plan["outro"],
        }
        if "verdict" in plan:
            props["timing"]["verdict"] = plan["verdict"]
        if plan["intro"]:
            props["timing"]["intro"] = [item["frames"] for item in plan["intro"]]
        props["voiceClips"] = clips
    if music is not None:
        name = f"music-job-{job_id}.wav"
        prepared_music(music, music_start, plan["total"] / FPS + 0.5, public / name)
        written.append(public / name)
        file, level, base = name, loudness(public / name) or -16.0, music_volume
    else:
        file, level, base = BEAT_FILE, loudness(public / BEAT_FILE) or -20.0, BEAT_VOLUME
    sound: dict = {"file": file, "volume": base, "loop": music is None}
    if voice_level is not None:
        # Under a line the music sits DUCK_BELOW_VOICE under the voice, and never louder than it is between lines.
        sound["duck"] = min(base, 10 ** ((voice_level - DUCK_BELOW_VOICE - level) / 20))
    props["music"] = sound
    return props, written


def _in_file(key: str) -> str:
    return key.replace(":", "-")


def _starts(episode: dict, plan: dict) -> dict[str, int]:
    """The frame each line's scene starts at."""
    at = 0
    found = {}
    for item in plan["intro"]:
        found[item["key"]] = at
        at += item["frames"]
    found["hook"] = at
    at += plan["hook"]
    found["product"] = at
    at += plan["product"]
    found["price"] = at
    at += plan["price"]
    for item in plan["extras"]:
        found["fit" if item["kind"] == "fit" else feature_key(episode, item["index"])] = at
        at += item["frames"]
    if "verdict" in plan:
        found["verdict"] = at
        at += plan["verdict"]
    found["outro"] = at
    return found


def cleanup(files: list[Path]) -> None:
    for file in files:
        file.unlink(missing_ok=True)


def report(path: Path) -> dict:
    """The length, the integrated loudness, the loudness range and the true peak of a finished MP4's sound, as CI reports
    them for a person to compare two renders by."""
    log_ = subprocess.run(
        [
            find_tools().ffmpeg,
            "-hide_banner",
            "-nostats",
            "-nostdin",
            "-i",
            str(path),
            "-vn",
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        check=False,
    ).stderr
    summary = log_[log_.rfind("Summary:") :] if "Summary:" in log_ else ""

    def number(pattern: str) -> float | None:
        found = re.search(pattern, summary)
        return float(found.group(1)) if found else None

    length = audio_seconds(find_tools().ffprobe, path)
    return {
        "seconds": round(length, 2) if length else None,
        "lufs": number(r"I:\s*(-?[\d.]+)\s*LUFS"),
        "lra": number(r"LRA:\s*(-?[\d.]+)\s*LU"),
        "true_peak": number(r"Peak:\s*(-?[\d.]+)\s*dBFS"),
    }


def fixture_lines(episode: dict, files: list[Path]) -> dict[str, dict]:
    """The lines of a sample episode as MP3 files made earlier in the app (one per line that is read, in the order of
    `lines_of`): what CI renders its two voice samples from, with no database and no call to a voice service."""
    wanted = lines_of(episode)
    if len(files) != len(wanted):
        raise VoiceError(f"Mẫu đọc {len(wanted)} câu nhưng có {len(files)} file giọng")
    made = {}
    for line, path in zip(wanted, files, strict=True):
        length = audio_seconds(find_tools().ffprobe, path)
        if not length:
            raise VoiceError(f"{line['label']}: file {path.name} không đọc được")
        begin, end = speech_span(path, length)
        made[line["key"]] = {"path": path, "seconds": length, "words": estimated_words(line["text"], begin, end)}
    return made
