# 2026-12-02 — "Hiệu ứng" also on a finished MP4 ("MP4 tải lên"), where the spec meant it

Follows [video-effects](2026-12-02-video-effects.md). The spec (Looper, "ở cột giữa, dưới Nhạc nền, trước Xuất video",
"Thay MP4") describes the page of an **"MP4 tải lên"** video, the ones Muse sends through MCP; the first PR built it
only for videos made from scenes. A member opened such a video and found no "Hiệu ứng". Both now have it.

## Decision

- On an upload video the "Hiệu ứng" card sits under "Nhạc nền", above "Xuất video" (`UploadEffects.tsx`, the same
  `EffectsCard`). The options are the video's own, so the team's saved styles work on both kinds.
- "Xuất video" (`finish.finish_mp4`) puts the effects on the **sent file's picture first**, then the texts over it, as
  the spec orders. The picture is re-encoded when any effect adds a filter (CRF 18 with grain), otherwise it is still
  copied untouched, so music alone stays lossless. The sound is never touched by effects.
- "Tự cân sáng" is measured **on the sent file at each export** (median YAVG, 2 samples a second), as the spec says;
  nothing is cached, so "Thay MP4" needs no clearing. A file that cannot be measured exports as shot, with a warning kept
  in the video's QC ("Hiệu ứng"). 10-bit or HDR sources are brought to 8-bit 4:2:0 before the effects.
- "Làm đều sáng" is `normalize` over the whole file here (the spec's meaning); a render without the filter skips it with
  the same kind of warning.
- The effects join the upload's fingerprint (`videos.effects_of`) only when on, so exports made before stay current, and
  turning one on makes "Xuất video" available.

## Not done

- No per-look preview pictures (spec §7), as before; the page's preview shows the sent file without effects.
