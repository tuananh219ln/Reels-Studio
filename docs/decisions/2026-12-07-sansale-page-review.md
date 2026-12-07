# 2026-12-07 — Săn Sale page: one status, a question before posting, the two line boxes side by side

First round of the owner's review of the Build PC screens and the Săn Sale page of video 797 (seven points; this PR is points 4 and 5
without the automatic internal name). The others are left for their own PRs.

## Decision

- **One truth about the MP4.** `mp4_outdated` (the status tag, the video list, the review gate `review.is_fresh` / `RENDER_OUTDATED`,
  the Instagram post) compared a Săn Sale video's MP4 with the fingerprint of its scenes, which it has none of, so the header said "MP4 chưa cập nhật"
  while the page said "MP4 đã khớp". They all use `videos.mp4_is_current` now, the check the publish route got in
  [the publish decision](2026-12-07-sansale-publish.md).
- **"Đăng bài" asks first when "Cần xem lại" is not empty** (any problem but "outdated", which already disables the button): a
  confirmation lists them, "Vẫn đăng" opens the posting drawer, "Quay lại sửa" does not. It does not lock the button: some of the problems
  are advice (a price that may be right), and a lock would have no way out but editing.
- **"Lời đọc và phụ đề": the caption and the spoken text side by side**, one row, each box as tall as its text (`Input.TextArea`
  with `autoSize`; Enter does nothing, a line has no line breaks). They wrap under each other on a narrow screen.
- **Not done here:** the automatic internal name ("Bộ n · Tập x · <part> <shortName>": what "Bộ n" is has to be said), and points 1, 2,
  3, 6 and 7 of the review.
