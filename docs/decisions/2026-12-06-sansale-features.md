# 2026-12-06 — Build PC episodes get "Tính năng" and "Hợp với ai" scenes

Asked by the owner after QC found the Build PC video too short (15.1 s against the channel's 20–75 s) and without a reason to
buy. The spec is `spec-doan-tinh-nang-sansale-buildpc.md` (the owner's note of 2026-12-06, from the competitor study). This
is the data, api and render half; the page to edit them is the next PR.

## Decision

- **Two optional blocks on a `sansale-buildpc` episode**, stored in the template's own shape: `features` (0–3 scenes: `label`
  up to 16 characters, `sub` up to 4 words, `caption` up to 20 words, `focus` a box in fractions 0–1 or `null`, `icon`) and
  `fit` (1–3 chips, a note, a caption), plus `variants.features` (`zoom` by default, `callout`, `split`).
  Nothing is stored for an empty block, so a video saved without them keeps the fingerprint of its last render and renders
  as before. A review ignores them.
- **They sit between the price and the progress board.** A feature scene is 3.2 s (4.0 s when its caption has more than 12
  words), the fit scene 3.0 s. Every frame from 300 on (progress, outro, sounds, captions, glitches) moves by their total, and
  the composition's length comes from `calculateMetadata` (450 frames plus the total); the beat loops. `episodes.ts` and
  `sansale.extra_frames` hold the same numbers (a test checks it).
- **A caption per scene**: the four captions of the episode stay as they were; a scene's own caption shows during that scene,
  and an empty one shows none.
- **Refused when saved** (422, by field): more than 3 features, a label over 16 characters, a sub over 4 words, a caption over
  20 words, an unknown icon or style, more than 3 chips. A `focus` outside 0–1 is clamped. **Warned, not blocking**
  (`extras_long`): the extra scenes together last over 14 s. A feature with no label is "còn ô trống" and blocks a render.
- **Left out of this PR on purpose**: a photo of its own per feature (`photo` of the spec) and the "ảnh dưới 800 px" warning,
  because the stock keeps one picture per product; they come with the product album. The chips' own icons, the leader line's
  detail and the "Gợi ý từ tên sản phẩm" button come with the page. The voice (the scene lasts as long as its audio) is
  still not made.
- **CI renders two new samples** (`Features-TufB760M`: three features and the fit scene, about 27 s; `Features-Focus`: a `split`
  scene with a `focus`) for a person to watch before this is merged (AGENTS.md).
