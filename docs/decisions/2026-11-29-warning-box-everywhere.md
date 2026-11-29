# 2026-11-29 — The same one-box warnings on the other screens

Follows [a scene's warnings in one box](2026-11-28-scene-warnings-grouped.md).

- **One component for strings**: [WarningBox](../web/src/components/WarningBox.tsx) shows a screen's yellow warnings as
  one box. Banned-word warnings ("Có từ cấm: “x”", "Bình luận ghim có từ cấm: “x”") with the same prefix become one
  line with the words as tags; three or more lines start folded to "N cảnh báo" and the first line; a lone warning
  shows as it is with no header to open.
- **Where**: the top of a video's scenes (total length, scene count), "Nội dung đăng" (caption, pinned comment), an
  uploaded MP4's warnings, "Xáo cảnh", "Chuyển động tiêu đề", the 30-day plan's import, an article's checks and its
  image composite.
- **Left as they were**: red blocking reasons everywhere (always open), the review card's "Chặn:/Cảnh báo:" list and the
  comment sets' warning lines (already one plain line each), single status alerts such as "đang chỉnh sửa" or a failed
  Fanpage check.
- No api change: the strings are the api's own.
