#!/usr/bin/env python3
"""Synthesises the 15 template sounds into assets/sfx/*.wav with FFmpeg (no download, nothing to license).

python3 scripts/make_sfx.py   (needs ffmpeg). Each file peaks near -1 dBFS; the mix applies the level per cue.
"""
import pathlib
import subprocess
import sys

OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "sfx"

# name -> (lavfi source, extra filters)
SOUNDS = {
    "whoosh_short": ("anoisesrc=d=0.35:c=pink:a=0.9", "highpass=f=500,afade=t=in:d=0.15,afade=t=out:st=0.15:d=0.2"),
    "whoosh_deep": ("anoisesrc=d=0.6:c=brown:a=0.9", "lowpass=f=1400,afade=t=in:d=0.3,afade=t=out:st=0.3:d=0.3"),
    "pop_click": ("aevalsrc='0.9*sin(2*PI*(500+4000*t)*t)*exp(-40*t)':d=0.08", ""),
    "ui_sweep": ("aevalsrc='0.6*sin(2*PI*(600*t+2200*t*t))*sin(PI*t/0.5)':d=0.5", ""),
    "type_tick": ("anoisesrc=d=0.03:c=white:a=0.8", "highpass=f=2500,afade=t=out:d=0.03"),
    "riser_1s": ("aevalsrc='0.7*sin(2*PI*(200*t+700*t*t))*t':d=1", ""),
    "impact_boom": ("aevalsrc='0.95*sin(2*PI*55*t)*exp(-4*t)+0.4*random(0)*exp(-30*t)':d=1", ""),
    "sub_drop": ("aevalsrc='0.9*sin(2*PI*(90*t-60*t*t))*exp(-3*t)':d=0.8", ""),
    "counter_tick": ("aevalsrc='0.8*sin(2*PI*1800*t)*exp(-120*t)':d=0.03", ""),
    "cash_kaching": ("aevalsrc='0.5*sin(2*PI*1318*t)*exp(-6*t)+0.5*sin(2*PI*1760*t)*exp(-6*t)*gte(t,0.12)':d=0.5", ""),
    "swipe_cut": ("anoisesrc=d=0.15:c=white:a=0.8", "highpass=f=1500,afade=t=in:d=0.04,afade=t=out:st=0.05:d=0.1"),
    "scan_beep": ("aevalsrc='0.7*sin(2*PI*1500*t)*sin(PI*t/0.12)':d=0.12", ""),
    "glitch_zap": ("aevalsrc='0.8*sgn(sin(2*PI*(300+8000*t)*t))*exp(-12*t)':d=0.15", ""),
    "success_ding": ("aevalsrc='0.8*sin(2*PI*1568*t)*exp(-7*t)':d=0.5", ""),
    "logo_sting": (
        "aevalsrc='0.35*(sin(2*PI*440*t)+sin(2*PI*660*t)+sin(2*PI*880*t))*exp(-2.5*t)':d=0.8",
        "",
    ),
}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (src, extra) in SOUNDS.items():
        chain = ",".join(x for x in (extra, "alimiter=limit=0.89:level=false") if x)
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-v", "error", "-f", "lavfi", "-i", src,
            "-af", chain, "-ar", "48000", "-ac", "1", str(OUT / f"{name}.wav"),
        ]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            print(f"{name}: {r.stderr.strip()}", file=sys.stderr)
            return 1
        print("wrote", name)
    (OUT / "LICENSE.md").write_text(
        "These sounds are synthesised by scripts/make_sfx.py from sine waves and noise.\n"
        "They contain no third-party material and may be used commercially without attribution.\n",
        encoding="utf8",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
