# 2026-12-05 — "Tạo tập n" makes a Săn Sale video from a part of the Cấu hình

PR 3 of 3 of `UI-SPEC-buildpc.md` (section 2). Follows [the video kind](2026-12-05-sansale-video-kind.md).

## Decision

- **The Cấu hình page makes `sansale-buildpc` videos**, no longer the ten-scene "Săn Sale Build PC" ones. The standalone form
  "Tạo tập Build PC" (`/videos`) still makes the old kind; it is not removed here.
- **`POST /api/videos` with `kind: "sansale-buildpc"` and `slot_id`** fills the episode in from the part
  (`sansale_buildpc.episode_for_slot`): number, part, art, short name, brand (the model starred), both prices, `owned` (the
  parts before it that have a video: their short name, deal price and saving), the next and the poll from the part order, and a
  look. `look` (1…10) is the member's pick; without it the look differs from the episode before (`sansale.pick_look`, the first
  from the part's number whose colour set and styles both differ). `sansale.LOOKS` is a copy of the template's ten looks,
  checked by a test against `episodes.json`. The part keeps the video, the product goes on the video (`VideoAffiliateProduct`).
- **Hook, specs and captions are drafts from the product's name and the two prices**: the hook is the part's name, "GIẢM" and
  "<saving>K?!"; the specs are the part and model, the deal price and the other shop's price; the captions use the spoken price
  ("hai củ bảy"). An AI draft is a later PR.
- **What the part must have**: a product (409 `slot_without_product`), a reference price (409 `slot_without_reference`), a deal
  price under it (422). The page locks "Tạo tập n" for the same three and says which beside the button.
- **The list says only where the episode stands as a file** ("Chưa render" / "Đã render"): posting and render are the video
  page's and the render job's, not wired yet. The spec's "run the render, then open the page" is therefore only "open the page".
- **The stock list names the part when it can**: the product list has no category, so a product is of a part when its name
  says so (`mainboard`, `ssd`, `vga`…); with none, the whole stock is shown and the page says so.
- **"Tạo tập Build PC" on `/videos` is a link to `/buildpc`**; the form that made the ten-scene kind (`NewEpisodeModal`) is
  removed. The api still accepts `video_mode: "buildpc"`, and the videos already made that way stay as they are.
- **A part the template has no drawing for** (GPU, case, power supply, cooler) has `art: "none"`: `Art.tsx` draws a neutral dashed
  frame with the part's name, never the main board's picture (the template's `Art` type gains `'none'`, and `Art` takes the
  `slot`). A person still has to watch a render with it against docs/ux-guidelines.md.
- **Not done**: the owned parts' names are the products' models.
