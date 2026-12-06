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
- **They start at frame 300 because the first three scenes have fixed lengths**: hook (0–77), product (77–180), price
  (180–300) do not depend on the content. `episodes.ts` names them (`HOOK_FRAMES`, `PRODUCT_FRAMES`, `PRICE_FRAMES`,
  `PRICE_END`); change the length of those three scenes and every mark from `PRICE_END` on has to move with it.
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
- **Still to do, named**: the QC after the render (a big text stands still at least 1.2 s, no scene stands still over 2.5 s, the
  length warning goes away at 20 s). Until the page exists, the only way in is `PATCH /api/sansale/{video_id}`; no MCP tool writes
  the episode yet. The claim "a video without the blocks renders exactly as before" is shown only by the fingerprint staying
  the same; compare `Mau01` and `Mau03` with the 15 s MP4s of the earlier PRs.
- **CI renders three new samples** (`Features-TufB760M`: three features and the fit scene, about 27 s; `Features-Focus`: a `split`
  scene with a `focus`; `Features-ShopPhoto`: a small 800 px picture and a narrow `focus` (w 0.25, zoom 2.4×) to show a blurred zoom) for a person to watch before this is merged (AGENTS.md).

## Follow-up (after the first MP4s were watched)

- **A feature scene without a `focus` moves in a way set by its order**: the first pans left, the second right, the third zooms
  in, slowly over the whole scene, so three scenes in a row do not share one frame. `callout` stands still.
- **Sansale draws no logo yet.** When it does, it uses the Page's logo (the brand tied to the video), shown only in the title
  scene and the closing scene; never the logo of the product's maker. Not part of this work.

## MCP tool (before the page)

- **`update_sansale_features`** writes `features`, `fit` and `variants.features` of a `sansale-buildpc` video through the same save
  as the page (`routes_sansale.patch_episode`: the same checks, the draft rule, the "chưa render lại" fingerprint). Its schema
  carries the limits (3 features, 16 characters, the icons, `focus` 0–1, 3 chips), so most refusals come back by field; the rest
  come from the page's check and now name the feature ("Tính năng 2: …"). A list of features replaces the old list, `fit` changes
  only the fields sent, `[]` and empty `tags` take the scenes away. It does not render; a review is refused (409 `not_buildpc`).
- **"Đọc video" already returns them** (`sansale.episode.features`, `fit`, `variants.features`): a test reads them back.
- The `x` of the `KHE RAM` box of `Features-ShopPhoto` moves from 0.70 to 0.72, off the ASUS lettering.
