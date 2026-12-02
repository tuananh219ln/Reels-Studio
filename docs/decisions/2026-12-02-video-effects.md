# 2026-12-02 — "Hiệu ứng": a colour look, brightness fix, grain and vignette for the whole video

Asked by Looper (spec "Hạt phim + Mẫu màu thời trang + Tự cân sáng", v1.0). Fashion and affiliate videos looked too
smooth and too saturated, and videos of different brightness came out different under one colour look.

## Decision

- A video gets five options (all off by default, so no video saved before renders differently and its MP4 stays
  current): `color_look` (`none`, `product_true`, `lookbook_warm`, `editorial_clean`, `vintage_film`),
  `auto_brightness`, `normalize_scenes`, `grain` (`off`, `light`, `medium`, `strong`) and `vignette`. They live in
  `video.options` like every other setting, with the same defaults and per-member defaults. Code:
  [grade.py](../../worker/src/reels_render/grade.py).
- The look is drawn **on each scene's picture before its text box goes on**, in the spec's fixed order: brightness,
  normalize, colour look, vignette, grain. The text therefore keeps its colours and stays sharp. (The render lays
  each scene's text box before joining the scenes, so one filter after the join would grade the text too.)
- **"Tự cân sáng" measures each scene's own picture at render time** (a photo's mean brightness; a clip's median
  YAVG at 2 samples a second), not one number for the whole video: a video here is many photos and clips, and one
  dark scene among bright ones is what the member sees. Nothing is stored, so there is no cache to clear when a picture
  is replaced (the spec's `measuredYavg` / "Thay MP4" do not exist here). A scene that cannot be measured renders as
  shot, with a warning.
- **"Làm đều sáng giữa các cảnh"** is `normalize` applied inside each scene, which stretches each scene toward the same
  range; a real across-scenes version needs the joined video and would grade the text. A render machine whose FFmpeg has
  no `normalize` skips it with a warning.
- A scene's **own colour preset** (the existing per-scene "Màu") replaces the video's colour look for that scene; the
  brightness fix, vignette and grain still apply.
- Grain renders with CRF 18 and `-maxrate 12M -bufsize 24M` (the template's CRF is 20 otherwise).
- The options are sent to a render machine only when on, so one on older code refuses the video rather than
  rendering it without them.
- **"Kiểu của đội"** is a team list in `app_settings` (`effect_presets`, `/api/settings/effect-presets`), like the text
  box styles: no table. A video copies the values, so editing or deleting a style changes no video.
- Choosing a colour look turns "Tự cân sáng" on with it; "Không" turns it off (the member can still flip it).

## Not done

- The spec's preview picture per look (§7): the tiles are text for now. A faithful thumbnail needs an FFmpeg-made
  frame per look, cached; a CSS imitation would show a different colour from the MP4.
- The preview in the editor does not show the effects; only the MP4 does.
- A person still has to watch a sample MP4 (AGENTS.md): grain at 1080×1920 on a phone, the four looks on real product
  photos, and the time added to a 40-second render (spec: at most +30%).
- Not in v1, as in the spec: `.cube` LUTs, per-scene brightness by scene detection, an intensity slider, a QC warning
  for `vintage_film` on affiliate videos.
