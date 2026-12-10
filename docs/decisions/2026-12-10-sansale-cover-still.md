# A Săn Sale video has a designed cover image

Date: 2026-12-10. Follows [the cover second](2026-12-10-sansale-cover-second.md), which named this "the next step".

**Decision.** Each Săn Sale render also makes a 9:16 cover with Remotion `still` (`Cover` in `remotion/sansale/src/Cover.tsx`, one
`Cover-<episode id>` composition per episode, rendered by `sansale_render.render_cover` with the same props and photos as the
video): the product photo large, the hook, the deal price and the discount, a Review / Build PC label, all inside the Reels,
TikTok and Shorts safe zone. It is the video's thumbnail and the image sent to Facebook (`set_cover`) and YouTube
(`thumbnails.set`). TikTok and Instagram only take a time in the MP4 (`video_cover_timestamp_ms`, `thumb_offset`), so they keep the
settled hook's frame (`cover_second`). "Đổi ảnh khác" in "Đăng bài" (`POST /api/sansale-cover/<id>`) replaces it with the member's
own picture, cut to 1080x1920.

**Why.** Members fixed the cover by hand on every post.

**Kept simple.** A cover that cannot be made leaves the frame of the hook as the thumbnail (the render stands). A new render
makes the designed cover again, so a picture the member chose is replaced; no flag keeps it.

**Not done.** The hook scenes are not redrawn to look like the cover, so TikTok and Instagram still show the hook's frame as it
is. That is a change to the video template and needs a person to watch a sample.
