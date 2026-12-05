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

## Done in this slice

- Migration 0161, the two columns, `sansale.py` with its tests, and `kind` and `sansale` in the video's payload.

## Not done yet

- Making a video of these kinds (`POST /api/videos` with a kind and an episode, and "Tạo tập n" on the Cấu hình page),
  the compact review page, the editing endpoint, the voice and music block, the render job.
