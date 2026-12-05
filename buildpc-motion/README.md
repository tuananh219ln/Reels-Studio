# buildpc-motion

Remotion project for the "Săn Sale Build PC" motion graphic. Spec and decision:
[docs/decisions/2026-12-04-buildpc-motion-remotion.md](../docs/decisions/2026-12-04-buildpc-motion-remotion.md).

## Make an episode

```bash
cd buildpc-motion && npm install
# 1. voice: download the narration WAV, run Whisper at word level -> episodes/ep01/words.json
#    {"duration": 52.8, "words": [{"word": "Dạo", "start": 0.1, "end": 0.4}, ...]}
# 2. photos: public/episodes/ep01/{hero,close,io}.png, then name them in episode.json (product.images)
npm run resolve -- episodes/ep01            # add --estimate to preview with the storyboard seconds
npm run render                              # out/video.mp4, silent, 1080x1920 30 fps CRF 18
python3 scripts/make_sfx.py                 # once: assets/sfx/*.wav
python3 scripts/mix.py --video out/video.mp4 --voice voice.wav --music music.mp3 --cues out/sfx_cues.json --out out
python3 scripts/qc.py out/master.mp4 | tee out/qc_report.txt     # needs numpy + ffmpeg
```

`npm run studio` previews it (run `resolve` first); `npm test` and `npm run typecheck` check the code.

Files: `src/plan.ts` (when things happen), `src/sfx.ts` (event → sound), `src/motion/` (frame → style),
`src/components/`, `src/blocks/index.tsx` (blocks A–J), `src/theme.ts` (colours, fonts).
