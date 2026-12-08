# 2026-12-08 — The "Đăng bài" drawer of the lists and the Săn Sale page posts to several platforms at once

Asked by the owner on issue #522 (screenshot of the video page's status card: "kiểu này").

## Decision

- **The drawer opened from a video list's "⋮" and from the Săn Sale page** (`PublishButton`, now with `multi`) is a pop-up (Modal, not a drawer; owner) that shows the platform
  rows of the video page's status card (`Platforms`, "Đăng lên N nền tảng", Đăng ngay / Hẹn giờ) instead of four tabs, one
  platform per visit. The old tabs (Page queue, TikTok posted directly, a post recorded by hand) sit under "Tùy chọn đăng khác".
- **Nothing else changes:** the video page keeps its status card and its own drawer; no api, data or worker change.
- **Schedule:** one time for all platforms. Facebook and Instagram go at that time; TikTok (a draft) and YouTube (a private
  upload) still go at once. The owner confirmed this is fine, since those two are drafts.
- **Out of scope of #522 as written** (it described a "Video slide" page that does not exist in this repo): a single
  `POST` taking a list of platforms, a server-held schedule for TikTok/YouTube, and dropping "Tiêu đề khi đăng".
- **Checks:** web typecheck and lint. The e2e suite was not run on this machine; the drawer opened from a list has no e2e test yet.
