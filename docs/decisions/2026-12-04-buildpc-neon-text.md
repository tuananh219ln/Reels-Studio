# 2026-12-04 — Build PC: the big text of the orange theme in the "Neon game" look

The owner liked the colours of PC Shopee's "Neon game" text ([2026-11-27-pc-text-styles.md](2026-11-27-pc-text-styles.md)) and
asked for Bungee in them.

## Decision

- The big texts of `orange-hud` (titles, the model, the "hợp với" lines, the feature titles) are Bungee, white, with a dark outline
  (`#0B1E2B`, 4 px, drawn as a ring of 16 hard shadows because a text outline is not reliable in the render's Chrome) and a cyan
  glow (`#3FE0FF` at 55%, 14 px blur). They come from the theme (`styles.outline`, `styles.neon`), as CSS `--dtext`.
- A word marked with the accent (`_big(..., "var(--accent)")`, e.g. "SĂN SALE") is drawn in the theme's `key` colour, `#5EF2D0` mint, as
  the marked words of "Neon game" are. The orange `accent` stays for frames, lines, chips and tile borders.
- The deal price keeps its own green glow and has no outline: its glow is tweened (`textShadow`), and a tween between shadow lists of
  different lengths would flicker. `red-hud` has no outline, no glow and no key colour (`--dtext:none`, `--key` is its accent).

## Not done

- The look is drawn in CSS, not by `pc_text.py` (that draws pictures for the FFmpeg render), so the two can drift: a change to
  "Neon game" there does not move this one.
- A person has to watch a rendered sample.
