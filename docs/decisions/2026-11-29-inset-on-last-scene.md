# 2026-11-29 — The last scene's "Ảnh chèn" is full width like the others

Asked by tuananh219ln the same day the layout shipped, from a screenshot of video 544, whose last content scene is a
dish ("6. Hẹ và gừng tươi") and was held to the old square.

- **Reverses one line of [2026-11-29 — full-width inset](2026-11-29-inset-full-width.md)** (from its spec): the last
  content scene no longer keeps the square. The app took "the last scene" for the call to action, which it often is
  not.
- A last scene with an inset laid out since that change (its `inset_layout` is already saved) lies full width at the
  next render. An older inset (no layout) stays square on every scene, with "Dùng bố cục full ngang".
- The title scene, Threads cards ("Thẻ") and slide videos are unchanged.
- The photo goes under the text the last scene draws: its own text box also where "Cộng dồn" captions or the compact
  text replace the other scenes'.

The render changes, so a person watches an MP4 whose last scene has an inset.
