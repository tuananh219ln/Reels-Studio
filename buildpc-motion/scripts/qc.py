#!/usr/bin/env python3
# QC motion graphic: python3 qc.py video.mp4 -> bang chi so PASS/FAIL, exit 1 neu truot
import subprocess, sys, re, numpy as np
f = sys.argv[1]
def ff(*args, err=False):
    p = subprocess.run(['ffmpeg', '-hide_banner', '-v', 'info' if err else 'error', '-i', f, *args], capture_output=True)
    return p.stderr.decode() if err else p.stdout
# 1) Chuyen dong: sai khac luma, 10 fps, 108x192
v = np.frombuffer(ff('-vf', 'fps=10,scale=108:192,format=gray', '-f', 'rawvideo', '-'), np.uint8)
v = v.reshape(-1, 192, 108).astype(float)
d = np.abs(np.diff(v, axis=0)).mean(axis=(1, 2))
run = longest = 0
for x in d:
    run = run + 1 if x < 0.3 else 0
    longest = max(longest, run)
events = sum(1 for i in range(len(d)) if d[i] > 8 and (i == 0 or d[i - 1] <= 8))
dur = len(v) / 10
# 2) Cat cung
cuts = ff('-vf', 'select=gt(scene\\,0.2),showinfo', '-f', 'null', '-', err=True).count('pts_time')
# 3) Am thanh
a = np.frombuffer(ff('-ac', '1', '-ar', '16000', '-f', 's16le', '-'), np.int16) / 32768
rms = [20 * np.log10(np.sqrt(np.mean(a[i:i + 8000] ** 2)) + 1e-9) for i in range(8000, len(a) - 16000, 8000)]
fr = np.array([np.abs(np.fft.rfft(a[i:i + 1024] * np.hanning(1024)))[256:].sum() for i in range(0, len(a) - 1024, 800)])
fl = np.maximum(0, np.diff(fr))
on = []
for i in np.where(fl > np.median(fl) + 4 * fl.std())[0]:
    t = (i + 1) * 800 / 16000
    if not on or t - on[-1] > 0.3:
        on.append(t)
eb = ff('-af', 'ebur128=peak=true', '-f', 'null', '-', err=True)
lufs = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', eb)[-1])
tp = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', eb)[-1])
checks = [
    ('Chuyen dong TB', d.mean(), d.mean() >= 2.5, '>= 2.5'),
    ('Khung thap nhat', d.min(), d.min() >= 0.3, '>= 0.3'),
    ('Dung im dai nhat (s)', longest / 10, longest / 10 <= 0.3, '<= 0.3'),
    ('Giay / su kien lon', dur / max(1, events), dur / max(1, events) <= 3, '<= 3'),
    ('Cat cung', cuts, cuts == 0, '= 0'),
    ('Giay / SFX', dur / max(1, len(on)), dur / max(1, len(on)) <= 3, '<= 3'),
    ('LUFS', lufs, abs(lufs + 14) <= 1, '-14 +-1'),
    ('True peak (dBFS)', tp, tp <= -0.5, '<= -0.5'),
    ('Nen am thap nhat (dB)', min(rms), min(rms) >= -30, '>= -30'),
]
ok = all(c[2] for c in checks)
for name, val, passed, thr in checks:
    print(f"{'PASS' if passed else 'FAIL'}  {name:<24}{val:8.2f}   (nguong {thr})")
print('KET QUA:', 'DAT' if ok else 'CHUA DAT')
sys.exit(0 if ok else 1)
