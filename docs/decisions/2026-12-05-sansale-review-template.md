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
- **The api stores a review in the template's own shape** (a change from the first version of `sansale-review`, which kept
  `review.fitFor` and `review.cta`): `review.fit`, a top-level `cta` and `series: 'review'`, so `episodes.json` is checked
  as it is, like Build PC, with no mapping in the tests. A review has no part of a series, so `sansale.check_episode`
  fixes what the template reads for one (`tap` 0, `slot` '', `owned` [], `next` '', `poll` ['', '']; `art` defaults to
  `none`, `shortName` to the plain brand and `callout` to the first two specs when the page sends none); `problems` does
  not count those empty fields. `art: 'keyboard'` and the outro `cta` are allowed values. The page's review block edits
  `review.fit` and `cta`.
- **No migration**: counted on production by the owner (read-only, `default_transaction_read_only=on`) at 23:20 on 2026-12-05, Vietnam time: `SELECT count(*) FROM videos WHERE kind = 'sansale-review'` returned 0, so the
  old `fitFor` shape is not stored anywhere that matters. A review made from the first version, if one exists, would be
  refused on its next save for having no `fit`; nothing is converted.
- **(Superseded by [2026-12-06-sansale-review-render.md](2026-12-06-sansale-review-render.md))** A review video still
  cannot be rendered from the app: the endpoint keeps answering 409 `sansale_render_soon` for `sansale-review`. Turning a stored review into the template's props (`id`, and a photo file for the picture)
  is its own PR, after a person has watched the sample. The template's props are now exactly what is stored (plus `id`).
- **CI renders the sample**: the `api-image` job's render step now also renders `Review-AulaAU75` and keeps the MP4 in the
  `sansale-samples` artifact. Per [AGENTS.md](../../AGENTS.md) a person watches it before this is done.
