"""The finish postfx.sh gives a "Săn Sale" video's sound: the QC's own audio check (qc.check_audio) must pass on a mix made
of the template's own sounds, as the template stacks them (docs/decisions/2026-12-07-sansale-audio-peak.md). A video of 28
seconds once came out at 0.0 dBTP (the QC wants −1 or lower) because the beat and the sound effects pile up and the AAC encode
adds to the peak."""

import subprocess
from pathlib import Path

from conftest import needs_ffmpeg

from reels_api import qc

TEMPLATE = Path(__file__).resolve().parents[2] / "remotion" / "sansale"
PUBLIC = TEMPLATE / "public"
# (file, second, volume): the beat under everything and the effects of a feature episode, at about where Episode.tsx puts them.
EFFECTS = [
    ("boom.wav", 0.2, 1),
    ("boom.wav", 0.7, 1),
    ("boom.wav", 1.3, 1),
    ("ting.wav", 4.2, 1),
    ("ticks.wav", 6.3, 1),
    ("kaching.wav", 8.5, 1),
    ("boom.wav", 9.1, 1),
    ("ting.wav", 11.3, 0.6),
    ("ting.wav", 14.6, 0.6),
    ("ting.wav", 17.9, 0.6),
    ("click.wav", 21.0, 1),
    ("click.wav", 21.3, 1),
    ("boom.wav", 24.3, 1),
    ("kaching.wav", 24.4, 0.7),
    ("ting.wav", 26.0, 1),
    ("boom.wav", 27.4, 1),
]


def run(*args: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


@needs_ffmpeg
def test_the_finished_sound_of_a_long_episode_keeps_its_true_peak_and_loudness(tmp_path):
    inputs = ["-stream_loop", "-1", "-i", str(PUBLIC / "beat.wav")]
    chains = ["[1:a]atrim=0:28,volume=0.45[beat]"]  # input 0 is the picture
    for number, (name, second, volume) in enumerate(EFFECTS, start=2):
        inputs += ["-i", str(PUBLIC / name)]
        chains.append(f"[{number}:a]volume={volume},adelay={int(second * 1000)}:all=1[e{number}]")
    mix = "[beat]" + "".join(f"[e{n}]" for n in range(2, len(EFFECTS) + 2))
    chains.append(
        f"{mix}amix=inputs={len(EFFECTS) + 1}:normalize=0:duration=first,aformat=sample_rates=44100:channel_layouts=stereo[a]"
    )
    raw = tmp_path / "raw.mp4"
    run(
        "-f", "lavfi", "-i", "color=c=0x202020:size=1080x1920:rate=5:duration=28",
        *inputs,
        "-filter_complex", ";".join(chains),
        "-map", "0:v", "-map", "[a]", "-t", "28", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(raw),
    )  # fmt: skip
    out = tmp_path / "out.mp4"
    subprocess.run(
        ["sh", (TEMPLATE / "postfx.sh").as_posix(), raw.as_posix(), out.as_posix()], check=True, cwd=tmp_path
    )
    checks = {item["id"]: item for item in qc.check_audio(out, 28.0, True)}
    assert checks["true_peak"]["status"] == "pass", checks["true_peak"]
    assert checks["loudness"]["status"] == "pass", checks["loudness"]
