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

- **The product scene stands on a hologram base** (`HOLO_CSS`): two rings tipped flat by CSS on a wrapper no tween touches (a
  tween would rewrite the transform and lose the tilt), the product floats 6 px and sways 2.5°, the brand is a faint
  watermark behind it. The photos are not cut out yet, so the base is partly hidden behind a photo's own background.

- **Photos are cut out by the member, not by the app**: the member finds a transparent PNG (Google) and pastes it, so `rembg` is not
  added to the worker. A scene shows its photo under the name the render gives the file (`assets/photo.<its extension>`:
  `buildpc_jobs.photo_info`, passed to `buildpc_scenes.build`). Until now the markup said `assets/photo.jpg` whatever the
  file was, so a pasted PNG never showed. A picture with real transparency also gives the product scene a rim light
  (`drop-shadow` of 40 px, accent at 35%); a photo with its own background does not, as it would only glow as a box.

- **A Build PC video draws no scene text over its graphics** (`videos.drawn_text`, used by the render job): each scene already
  draws its own words, so the scene's "text" (kept as the editor's note, and as the title/cover text) is not laid on the clip a
  second time. `tier_warnings` has nothing to say about text that is not drawn. Existing episodes change on their next render.
- **Bungee is the display font of the orange theme** (`theme.fonts.display`; `red-hud` keeps Be Vietnam Pro): the big texts (prices,
  titles, the model, the brand watermark) are drawn in it at weight 400 (Bungee has one; 900 would only be smeared), and
  `fit_size` measures in the font the text is drawn in, so a line never overflows. The motion page loads both fonts.

- **Only the scenes that show the product's photo count as needing one** (`buildpc_scenes.NEEDS_PHOTO`: product, features, fitfor): `buildpc_state.photo_scene_ids` tells the page, whose "Ảnh" step and "Lấy ảnh Google" button then ignore the graphic-only scenes.

- **The reference prices are stacked cards, struck through once** (`refprice`): the cards slide up in turn, then one accent line crosses the stack. The price count-down to the deal stays in the deal scene.

## Not done

- The rest of the spec: short scenes (1.5–2.5 s), its name typed in letter by letter, word-timed events from the voice
  (Whisper, dropped by the 2026-12-03 decision), CRF 18, scene transitions with sounds. Each needs its own decision.
- A person has to watch a rendered episode against [ux-guidelines](../ux-guidelines.md). Only still frames of the board scenes
  were looked at here (headless Chrome, no GSAP), never the motion or a rendered MP4.
- Whether grain, grid and specks stay light enough to encode well at the low bitrate the render uses today is not measured.
