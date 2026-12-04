# 2026-12-04 — Build PC: one background and one always-on motion for every scene, tiles for the board

From the team's spec "Đặc tả bố cục, chuyển động, hình ảnh và giao diện" (series Săn sale build PC) and a competitor's
"danh sách linh kiện" scene that the owner pointed to. The spec is large; this is its first slice, the visual system.

## Decision

- **Every scene gets the same four background layers and the same motion that never stops** (`buildpc.stage_layers`,
  `buildpc.stage_anim`, used by `_shell` and by the `deal` and `features` builders): colour `bg`, a 72 px grid, an accent floor glow,
  a vignette with grain; the grid drifts, the glow breathes, specks rise, the camera pushes in 1.00 to 1.06. The specks
  and the grain come from seeded generators, so a scene still renders the same frames (no `Math.random`, no clock).
- **The motion runs for the scene's whole length.** This does not reverse "an entrance keeps its speed whatever the
  narration's length" ([2026-12-03-buildpc-video.md](2026-12-03-buildpc-video.md)): the scene's own entrances still do; only
  the layers under it follow `seconds`, as the spec asks (the camera goes 1.00 to 1.06 across the scene). The test that pins the
  entrance now compares the markup without those layer lines.
- **The orange theme takes the spec's palette**: `bg` #07070A, `positive` #2BF5A0, `card` #121318, white text; `warn` and
  `muted` are tokens of both themes. This changes "only the accents change, the black stays"
  ([2026-12-04-buildpc-voice-theme.md](2026-12-04-buildpc-voice-theme.md)) for `orange-hud`; `red-hud` is unchanged. Episodes
  keep the theme they were stored with.
- **The board's parts are tiles** (`_tile`): a line icon, the name, a padlock while not hunted (dimmed to 40%), a SALE flag
  once hunted, a blinking border on the part of this episode. Both the "danh sách linh kiện" and "tiến độ" scenes use it. The
  class names (`card`, `card now`, `cell on`, `cell now`) are unchanged.

## Not done

- The rest of the spec: short scenes (1.5–2.5 s), hologram base and rim light, `rembg` cut-outs, word-timed events from the voice
  (Whisper, dropped by the 2026-12-03 decision), CRF 18, scene transitions with sounds. Each needs its own decision.
- A person has to watch a rendered episode against [ux-guidelines](../ux-guidelines.md). Only still frames of the board scenes
  were looked at here (headless Chrome, no GSAP), never the motion or a rendered MP4.
- Whether grain, grid and specks stay light enough to encode well at the low bitrate the render uses today is not measured.
