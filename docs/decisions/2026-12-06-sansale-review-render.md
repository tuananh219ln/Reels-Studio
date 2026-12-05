# 2026-12-06 — A review video renders in the app like a Build PC episode

Asked by the owner after watching the CI sample `Review-AulaAU75` ([review template](2026-12-05-sansale-review-template.md)).
It ends the 409 `sansale_render_soon` of [2026-12-05-sansale-video-kind.md](2026-12-05-sansale-video-kind.md).

## Decision

- **Both kinds render through the same `sansale_render` job.** `POST /api/videos/{id}/render` no longer refuses
  `sansale-review`; it applies the same check as for Build PC (`sansale.blocking`, 409 `sansale_blocked`). The code
  `sansale_render_soon` is gone from the api.
- **No mapping step was needed.** Since [the review template](2026-12-05-sansale-review-template.md) the api stores a review
  in the template's own shape (`series`, `review.fit`, top-level `cta`, the fixed part fields), so the worker passes the stored
  episode (plus `id`, and `photo` as a file name) to Remotion as it is, the same code for both kinds.
- **The page's main button is the same for both**: Render / Chờ render… / Đang render… / Render lại / Đã render.
- **Still not here**: a product photo for a review (`photo` is only filled from a Cấu hình part; a review shows its drawing,
  `none` by default, until a photo is chosen on the page), the "Đăng bài" step, a progress percentage.
- **A person watches a review MP4 made in the app** (AGENTS.md): the CI sample was watched; the first real one needs the same.
