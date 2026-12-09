# A Săn Sale video's cover is its settled hook

Date: 2026-12-10

**Decision.** The thumbnail and the cover second given to Instagram (`thumb_offset`), TikTok
(`video_cover_timestamp_ms`) and YouTube (`thumbnails.set`) are the hook 2.0 s in, after the intro (`sansale_render.cover_second`,
through `videos.motion_cover_second`). All three hook lines are in place then; before this the platforms chose their own frame,
and the thumbnail was taken at 1.5 s, while the lines were still moving.

**Why.** Members fixed the cover by hand on every post. A designed cover image (Facebook and YouTube accept one) is the next step.
