# 2026-12-05 — `remotion/sansale/`: the 15-second "Săn Sale Build PC" video template

Asked by the owner (spec "SPEC.md" of `remotion/sansale/`): a short vertical video made from one `Episode` object, with
10 colour sets and swappable hook, product, price, outro and transition styles.

## Decision

- **It lives in `remotion/sansale/` and uses the pinned package of `remotion/`** (see
  [2026-12-04-remotion.md](2026-12-04-remotion.md)): no `package.json` of its own, run from `remotion/` with
  `--public-dir=sansale/public`. It is not wired into the render pipeline, the worker image or any job type.
- **Fonts are files in the repo** (`public/fonts/`, all OFL), not the network and not fonts installed on a machine, so
  every machine renders the same Vietnamese letters. Each colour set has its own title font.
- **The sample sounds and `main.png` are committed**; `make-sfx.sh` can make the sounds again. They are placeholders:
  replace them with licensed sounds before posting. Every price in `episodes.ts` is a sample.
- `postfx.sh` adds bloom, a vignette and loudness normalisation (I=-13, TP=-1.5; the one-pass result is about -15 LUFS).

## Not done

- A person has watched stills of two episodes (first and ninth second) and of the price tag; nobody has watched a whole
  video with its sound, or the other styles in motion.
- No automated test: it is a design template, checked by `tsc` and by rendering.
