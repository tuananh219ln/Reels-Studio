# 2026-12-04 — "Săn Sale Build PC" motion graphic as a separate Remotion project (`buildpc-motion/`)

Asked by Looper ("Spec Motion Graphic – Săn Sale Build PC", 2026-12-04): each episode is one seamless motion-graphic
clip that meets measured targets (motion, no hard cuts, a sound every 3 s, −14 LUFS), checked by an automatic `qc.py`.

This **reverses "Remotion stays out"** ([decisions.md](../decisions.md) 2026-10-31, 11-07, 11-23, and
[2026-12-03-buildpc-video.md](2026-12-03-buildpc-video.md)). The user was asked and chose Remotion on 2026-12-04.

## Decision

- **A separate project, `buildpc-motion/`** (React + TypeScript, Remotion 4). It is not part of the api, the worker
  or the render core, and no job type is added. The HyperFrames + FFmpeg "Build PC" scenes in `api/` stay as they are;
  nothing is removed or switched off by this change.
- **Licence is the owner's to settle.** Remotion's licence is paid for a company above three people; the team is about
  five. Using this project for the team's videos needs that cost accepted. The code lives apart so it can be dropped
  without touching the app.
- One episode = `episodes/<ep>/episode.json` + `words.json` (Whisper, word level). `scripts/resolve-cues.ts` turns
  `"word:<text>"` anchors into frames (error if a word is missing; `--estimate` uses the storyboard seconds so a
  preview can be made before the narration exists).
- **`src/plan.ts` is the single timeline**: components animate from it and `src/sfx.ts` derives the sound cues from the
  same events, so a picture and its sound cannot drift. Cues keep ≥ 4 frames apart and ≤ 2 sounds together.
- Sounds are synthesised by `scripts/make_sfx.py` (FFmpeg); nothing to license. `scripts/mix.py` makes `master.mp4`
  and `clip_sfx.mp4`. `scripts/qc.py` is the spec's script unchanged (needs numpy).

## Deviations from the spec

- Blocks are in one file (`src/blocks/index.tsx`), and `mix.sh` is `mix.py`; episode images go in
  `public/episodes/ep01/` (Remotion's `--public-dir`), not `episodes/ep01/assets/`.
- Block-to-block `morph` is real only for the mainboard outline, the cart → board, the hero → ref/deal/outro boxes;
  other hand-overs use `zoomThrough` or `exitBlur`. The zoom is on the whole outgoing block.
- `episode.json` anchors are keyed by name (`anchors`), not listed per event, because events are fixed in `plan.ts`.

## Not done

- **Nothing was rendered.** Tests (7) and `tsc` pass, but no frame, no MP4, no `qc.py` run and no sound mix were made
  on this machine. A person must render ep01, run `qc.py` (9 checks) and watch it against the spec's manual list.
- Inputs still missing: the three product photos, the channel logo, background music, the real `words.json`, the three
  reference prices of block F (placeholders equal to the reference price), and the anchor words (guesses; check
  them against the real narration).
- Loading `clip_sfx.mp4` into Reels Studio ("Video xuyên suốt") is not wired; that needs a decision on whether Reels
  Studio keeps the clip's audio.
