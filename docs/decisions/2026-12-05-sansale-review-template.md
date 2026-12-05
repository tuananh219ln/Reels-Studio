# 2026-12-05 — The template has a "Review đơn" look: Review.tsx, keyboard art, REVIEWS and the `cta` outro

Asked by the owner after [the render worker](2026-12-05-sansale-render-worker.md) and the glyph fix. The first part of the
series that [2026-12-05-sansale-video-kind.md](2026-12-05-sansale-video-kind.md) left open ("the review template is not made
yet").

## Decision

- **Ported from the owner's sansale v6, only the Review parts**: `src/Review.tsx` (`ReviewVerdict`, `OutroCta`), the
  `keyboard` branch of `Art.tsx`, `series`/`review`/`cta` and the `REVIEWS` array in `episodes.ts` (with `Review-AulaAU75`),
  the review scene and `cta` outro in `Episode.tsx`, the review header in `Variants.tsx`, the Review parts of `SPEC.md`.
  Everything else in the repo is newer than v6 and was not overwritten; the repo's `Art` (with `slot` and `photo`) is kept
  and only gains the `keyboard` drawing.
- **The template's shape and the api's differ, on purpose for now.** The template reads `series: 'review'`, `review.fit`
  and a top-level `cta`; the api stores a review with `review.fitFor` and `review.cta`, and no part (`tap`, `slot`, `art`,
  `owned`, `next`, `poll`). `test_sansale.py` maps one to the other (`review_as_stored`) to check the sample is accepted and
  nothing but the part is lost. The outro `cta` is now an allowed look (`sansale.VARIANTS`).
- **A review video still cannot be rendered from the app**: the endpoint keeps answering 409 `sansale_render_soon` for
  `sansale-review`. Turning a stored review into the template's props (the mapping above, `shortName`, `callout`, `art`)
  is its own step, after a person has watched the sample.
- **CI renders the sample**: the `api-image` job's render step now also renders `Review-AulaAU75` and keeps the MP4 in the
  `sansale-samples` artifact. Per [AGENTS.md](../../AGENTS.md) a person watches it before this is done.
