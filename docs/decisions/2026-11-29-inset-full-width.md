# 2026-11-29 — "Ảnh chèn" lies across the frame under the text, with equal margins

Asked by tuananh219ln from a written spec ("Spec: Ảnh chèn full ngang và quy tắc crop", @Looper; the layout of a
competitor's "Hẹ nấu đậu phụ"; example video 544). It **changes**
[2026-11-12 — inset square and place window](2026-11-12-inset-square-and-place-window.md): the 30–45% square flush with
the bottom edge is no longer what a new inset is.

- **Where:** across the frame (1080 px at "Cỡ ảnh" 100%, 30–100%), under the scene's text, `top = textBottom +
  (1920 − textBottom − height) / 2`. The room is `1920 − textBottom − 2 × gap`; "Lề trên/dưới" is 86 px by default,
  0–300, per video (and per member in "Thiết lập mặc định") and per scene.
- **Crop, "Khung ảnh" turned from across to down** ([inset.py](../../worker/src/reels_render/inset.py)): a photo that
  fits is kept whole; one losing at most 20% of its height is cut to the room; a taller one is shrunk whole. "Không
  cắt" shrinks every photo that does not fit. The cut sits in the middle unless slid ("Vị trí cắt", 0–100). The spec's
  "keep the main dish" has nothing to clone: "Khung ảnh" has no subject detection
  ([2026-11-23](2026-11-23-photo-framing.md)), it takes the middle.
- **Placed by hand** (dragged, or "Mép trên"): the photo stays there whatever the text does, in the room from its top
  edge to the margin above the frame's bottom, so switching to hand at the same place changes nothing. "Vị trí gốc" is
  automatic again. A full-width inset never moves the scene's text.
- **Too little room** (text placed low): the photo keeps at least 320 px of room, over the text if need be, and the
  scene warns. A photo shown more than 2× its own pixels warns too. "Chữ đang đè lên ảnh chèn" is gone for one that
  places itself.
- **Corners:** square when it reaches both sides, rounded when narrower (owner's choice).
- **Only a "Video xuyên suốt"** (owner's choice, asked: the spec also named "Slide ảnh"). The
  [2026-11-09 rule](../decisions.md) stands: a slide video's photo already fills the frame, framed by "Khung ảnh".
- **Not on the title, the last content scene (the call to action) or a Threads card ("Thẻ"):** they keep their old look.
- **Older videos do not change:** `scene_layers.inset_layout` (migration 0143) is null for every layer already there,
  which stays the square, with "Dùng bố cục full ngang" to switch one. Every inset turned on, added by the assistant
  or made by a script from now on is laid out, also on an older video.
- **A render machine on older code** refuses a video with one (`RenderOptions.inset_layout`) instead of drawing the
  square.
- The page works the same geometry out while dragging
  ([inset.ts](../../web/src/components/video/preview/inset.ts)); the two must stay in step.

The render changes, so a person watches a sample MP4 (square, 4:3, 4:5 and 9:16 photos; one with "Lề" 160; the last
scene) before this is called done.
