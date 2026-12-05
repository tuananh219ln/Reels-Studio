# 2026-12-05 — The worker renders "Săn Sale" videos: Remotion in the worker image, a `sansale_render` job

Asked by the owner right after [the Build PC page](2026-12-05-sansale-buildpc-page.md). This is the "separate decision"
that [2026-12-04-remotion.md](2026-12-04-remotion.md) said wiring Remotion would need, and it reverses that decision's
"not in the render path".

## Decision

- **`api/Dockerfile.worker` carries Remotion**: `npm ci` of the pinned `remotion/package-lock.json` (Remotion 4.0.548),
  `npx remotion browser ensure` (the Chrome Headless Shell Remotion renders with, fetched at build time), and the
  template `remotion/sansale` with its fonts and sounds. A render needs no network. The build ends with a smoke test
  (`python -m reels_api.sansale_render`: the sample episode through the same code), so an image whose Chrome or packages
  cannot render fails to build, as it does for HyperFrames.
- **A new job kind `sansale_render`** (`sansale_render.py`), queued by `POST /api/videos/{id}/render` for a
  `sansale-buildpc` video (the 409 `sansale_render_soon` stays for `sansale-review`, whose template is not made yet). It
  refuses data a render must not start with (`sansale.blocking`: empty text, deal price not under the reference price,
  too long hook or spec; 409 `sansale_blocked` at the endpoint, the job's own failure message in the worker), runs
  `remotion render --props=<episode>` then `postfx.sh`, and keeps the MP4 and a frame of it as thumbnail through the same
  fields every render uses (`mp4_key`, `qc`, `rendered_signature`) plus `videos.sansale["rendered"]`. One job per video,
  the lock, "Thử lại", the restart rerun and the review reset after a render treat it as a `render`.
- **The episode has a product photo**: `episode.photo`, a stock product id (`AffiliateProduct`), filled in from the part's
  product when it has a picture. The worker copies the product's large picture from the app's storage into
  `remotion/sansale/public/` as `photo-job-<id>.webp` for the render only and removes it after (even on failure), and the
  template (`Art`) shows it instead of the drawing, fitted whole inside the square. A product that lost its picture fails
  the job with the way out; it never silently falls back to the drawing. `photo` is part of the fingerprint.
- **Not done here**: a progress percentage (the job has no progress channel; the page says "Đang render…"), posting a
  Săn Sale video (the "Đăng bài" step), the review template, and a toggle in the page to choose the drawing over the photo.
- **A person watches the sample MP4** ([AGENTS.md](../../AGENTS.md)): this PR changes the video template, so it is done
  only when someone has watched a render with and without a photo.

## If the deploy fails: back to the old worker image

The change is additive (a new job kind, a new column-free episode key), so the old worker image still runs everything else.
1. Revert the merge commit of this PR on a branch (`git revert -m 1 <merge commit>`) and merge that PR; CI deploys the
   previous Dockerfile. Or, faster, redeploy the previous worker image from Coolify's deployment history (the owner does
   this by hand; agents never touch production).
2. A `sansale_render` job queued meanwhile is failed by the old worker with "Loại job không hỗ trợ: sansale_render"; the
   video keeps its data, and "Render" can be pressed again once the new image is back. Nothing else needs a rollback: no
   migration, and videos of other kinds never use Remotion.
