# 2026-12-07 — A rendered Săn Sale video is posted from its own page

Asked by the owner after [the voice and music PR](2026-12-07-sansale-voice-music.md). It ends the "the 'Đăng bài' step" of
[the render worker](2026-12-05-sansale-render-worker.md) and [the review render](2026-12-06-sansale-review-render.md).

## Decision

- **The page shows "Đăng bài"** (`PublishButton`, the drawer of every other video: now or a time, one of the member's Pages,
  the first comment) beside the Render button, once the video has an MP4 that matches its data. While the data changed after the
  render it is a disabled button with the reason; the posts the video has are listed in "Khi đăng".
- **"The MP4 is current" is the video's own fingerprint for a Săn Sale video** (`videos.mp4_is_current`: `sansale.signature` of the
  episode and the sound settings). The publish route, the Page queue (`page_queue.problem`) and the publish job's check used the
  scenes' fingerprint, which a video with no scenes never matches, so no such video could have been posted.
- **Not changed:** the review gate (`review.publish_blocker`), the caption and the first comment (the Đăng bài drawer's), and what
  the worker sends to Facebook.
- **Not done:** posting on a schedule when a render ends (issue #108) and the "Đăng bài" of the video list for these videos
  (it opens the same drawer, untested here).
- **Checks:** api tests for both sides of the rule (`test_sansale_video.py`), lint and typecheck of the web. The api tests
  need Postgres, which the machine of this branch did not have, so CI is their first run.
