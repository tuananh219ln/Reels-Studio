#!/usr/bin/env python3
"""Mix (spec section 5): voice + music (ducked) + sound effects -> master.mp4 and clip_sfx.mp4.

python3 scripts/mix.py --video out/video.mp4 --voice voice.wav --music music.mp3 --cues out/sfx_cues.json --out out
"""
import argparse
import json
import pathlib
import subprocess
import sys

SFX_DIR = pathlib.Path(__file__).resolve().parent.parent / "assets" / "sfx"
FIRST_CUE_INPUT = 3  # 0 video, 1 voice, 2 music, then one input per cue


def sfx_graph(cues: list[dict], dur: float) -> tuple[list[str], list[str]]:
    """(ffmpeg input args, filter lines) that place every cue and sum them into [sfx]."""
    args: list[str] = []
    filters: list[str] = []
    for i, c in enumerate(cues):
        args += ["-i", str(SFX_DIR / f"{c['file']}.wav")]
        ms = int(round(c["t"] * 1000))
        chain = []
        if c.get("pitch"):  # +-2 semitones, fixed seed upstream
            chain.append(f"asetrate=48000*{2 ** (c['pitch'] / 12):.5f},aresample=48000")
        chain += [f"volume={c['db']}dB", f"adelay={ms}|{ms}"]
        filters.append(f"[{FIRST_CUE_INPUT + i}:a]{','.join(chain)}[s{i}]")
    labels = "".join(f"[s{i}]" for i in range(len(cues)))
    filters.append(f"{labels}amix=inputs={len(cues)}:normalize=0:dropout_transition=0,apad,atrim=0:{dur},alimiter=limit=0.89[sfx]")
    return args, filters


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])


def main() -> None:
    ap = argparse.ArgumentParser()
    for name in ("video", "voice", "music", "cues", "out"):
        ap.add_argument(f"--{name}", required=True)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads(pathlib.Path(a.cues).read_text(encoding="utf8"))
    dur, cues = data["duration"], data["cues"]
    if not cues:
        sys.exit("no sound cues")

    cue_args, sfx = sfx_graph(cues, dur)
    inputs = ["-i", a.video, "-i", a.voice, "-stream_loop", "-1", "-i", a.music, *cue_args]
    tail = ["-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-b:a", "192k", "-t", str(dur)]

    # Sound effects alone: what Reels Studio takes with the clip (it adds the voice and the music itself).
    run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *inputs, "-filter_complex", ";".join(sfx),
         "-map", "0:v", "-map", "[sfx]", *tail, str(out / "clip_sfx.mp4")])

    # Full mix: voice -16 LUFS with EQ and 3:1 compression, music -24 LUFS ducked by the voice
    # (attack 80 ms, release 400 ms), effects not ducked, then -14 LUFS / -1 dBTP on the master.
    mix = [
        "[1:a]highpass=f=80,loudnorm=I=-16:TP=-3,acompressor=ratio=3:threshold=0.1,asplit=2[v][vsc]",
        f"[2:a]loudnorm=I=-24:TP=-3,atrim=0:{dur}[m0]",
        "[m0][vsc]sidechaincompress=threshold=0.03:ratio=2:attack=80:release=400:makeup=1[m]",
        "[v][m][sfx]amix=inputs=3:normalize=0:duration=longest,loudnorm=I=-14:TP=-1:LRA=11,"
        f"atrim=0:{dur}[a]",
    ]
    run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *inputs, "-filter_complex", ";".join(sfx + mix),
         "-map", "0:v", "-map", "[a]", *tail, str(out / "master.mp4")])
    print("wrote", out / "master.mp4", out / "clip_sfx.mp4")


if __name__ == "__main__":
    main()
