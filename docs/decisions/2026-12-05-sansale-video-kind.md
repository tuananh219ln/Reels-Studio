# 2026-12-05 — A video has a kind: "Săn Sale" videos come from one episode and the Remotion template

Asked by the owner (`UI-SPEC-buildpc.md`, PR 2 of 3 after [the video page declutter](2026-12-05-video-page-declutter.md)).
The owner's answers on 2026-12-05 settled the three points where the spec met earlier decisions.

## Decision

- **A video has a `kind`** (`videos.kind`, migration 0161): `chia-canh` (every video there is, made of scenes),
  `sansale-buildpc` and `sansale-review`. Every existing video is `chia-canh`.
- **A "Săn Sale" video keeps its episode in `videos.sansale`** (`{"episode": …, "rendered": <fingerprint>}`), in the
  keys of `remotion/sansale/src/episodes.ts` so the render job can pass it to Remotion as it is. `sansale.py` checks it
  (`check_episode`), fingerprints what the render reads (`signature`: a changed hook says "dữ liệu đã đổi, chưa render
  lại", a changed publish title does not) and lists what is wrong with the names of the inputs to fix (`problems`).
- **This replaces "Săn Sale Build PC" made of ten HyperFrames scenes**
  ([2026-12-03-buildpc-video.md](2026-12-03-buildpc-video.md)) for new episodes made from a Cấu hình. Videos already made
  in mode `buildpc` stay as they are and are not made again; they are not migrated.
- **No switching of kinds in this PR.** The spec's "Đổi kiểu video" and "Nâng cao" are left out, so `buildpc` mode's rule
  (never switched to or from) is not reversed here.
- **The Render button says "Sắp có" until the worker is wired.** Wiring is its own PR right after this series' page:
  Node, Remotion and Chrome in `api/Dockerfile.worker`, a `sansale_render` job that runs `remotion render` then
  `postfx.sh` (fonts are files in `remotion/sansale/public/fonts`, no network). That PR reverses the "wiring is a separate
  decision" of [2026-12-04-remotion.md](2026-12-04-remotion.md) and gets its own decision file.

## Slice 2: making and editing

- **One source for the episode's shape: the template.** `remotion/sansale/episodes.json` is what `episodes.ts` exports
  (`export-episodes.ts`, Node 22.6+). `test_sansale.py` checks every sample against `sansale.check_episode` and that no key is
  dropped, so a change to the template's `Episode` type the api does not follow fails the test. Where Node can read
  TypeScript, a second test also checks the JSON is still what `episodes.ts` exports. The api CI job has no Node, so there only the first
  test runs; the "web" job (Node 22) has a step that runs `export-episodes.ts` and `git diff --exit-code` on the JSON, so a
  template change without the new JSON fails CI (the owner agreed to this `.github` change, 2026-12-05).
- **The fingerprint covers the theme and every variant** (and the `fx`), so changing the template needs a new render. The post's
  title and the time a price was typed do not.
- **`POST /api/videos` with a `kind`** makes the video from `episode` alone: `has_script` stays false, there are no scenes, no job
  and no script. Nothing pretends to have a scene: `can_render` is false (it needs `has_script`), and `POST …/render` on such a
  video is 409 `sansale_render_soon` until the worker is wired. The post's title is `videos.sansale["post_title"]` (`title_of`).
- **`PATCH /api/sansale/{id}`** changes part of the episode (`sansale.merged`: a key replaces, `variants`, `callout`, `review` and
  `fx` merge field by field) and/or the post title, and returns the video, whose `sansale.problems` is the fresh list (the
  warning box). The episode is saved as a *draft*: empty texts and a deal price not under the reference price are kept
  while typing and named in `problems` (`empty`, `price_order`); a wrong colour set, a wrong number of lines or a price that is
  not a number is refused (422). A price change sets `priced_at`; "giá đã quá 24 giờ" counts from it.

## Slice 3: the page

- `SansaleReview` draws a "Săn Sale" video's page (docs/ux-guidelines.md, "A Săn Sale video's page").
- **The colour sets and the ten looks come from the template, not a copy**: `remotion/sansale/export-looks.ts` writes
  `web/src/components/video/sansaleTemplates.json` (THEMES and TEMPLATES), `sansaleTemplates.ts` reads it, and a second step
  of the "web" job fails when the committed JSON differs from the export, as for `episodes.json`.

## Not done yet

- "Tạo tập n" on the Cấu hình page (PR 3), the voice and music block, "Nhân bản", and the render job. The "Render" and
  "Đăng bài" buttons for these videos depend on the worker's MP4.
