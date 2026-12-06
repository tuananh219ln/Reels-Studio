"""CI's measurement of postfx.sh's compressor on one render's raw sound (docs/decisions/2026-12-07-sansale-voice-music.md): the
raw MP4 Remotion wrote is put through the finishing chain with several compressor thresholds (and none), encoded to AAC as the
finished video is, and each result's loudness, loudness range and true peak are printed as a table. It changes no file the app
uses; `python -m reels_api.sansale_audio_trial <raw.mp4> [threshold ...]`."""

import subprocess
import sys
import tempfile
from pathlib import Path

from reels_render.ffmpeg import find_tools

from .sansale_voice import report

LOUDNORM = "loudnorm=I=-14:TP=-3:LRA=11"
DEFAULT_THRESHOLDS = ("0.1", "0.2", "0.3", "0.5")


def chain(threshold: str | None) -> str:
    compressor = f"acompressor=threshold={threshold}:ratio=4:attack=3:release=60," if threshold else ""
    return compressor + LOUDNORM


def trial(raw: Path, thresholds: tuple[str, ...]) -> list[dict]:
    found = []
    with tempfile.TemporaryDirectory() as folder:
        for threshold in (None, *thresholds):
            target = Path(folder) / f"{threshold or 'none'}.m4a"
            subprocess.run(
                [
                    find_tools().ffmpeg,
                    "-v",
                    "error",
                    "-y",
                    "-i",
                    str(raw),
                    "-vn",
                    "-af",
                    chain(threshold),
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    str(target),
                ],
                check=True,
                capture_output=True,
                timeout=300,
            )
            found.append({"compressor": f"threshold {threshold}" if threshold else "không nén", **report(target)})
    return found


def main(raw: Path, thresholds: tuple[str, ...]) -> None:
    print("| bộ nén | giây | LUFS | LRA | đỉnh thật dBTP |")
    print("| --- | --- | --- | --- | --- |")
    for row in trial(raw, thresholds):
        print(f"| {row['compressor']} | {row['seconds']} | {row['lufs']} | {row['lra']} | {row['true_peak']} |")


if __name__ == "__main__":
    main(Path(sys.argv[1]), tuple(sys.argv[2:]) or DEFAULT_THRESHOLDS)
