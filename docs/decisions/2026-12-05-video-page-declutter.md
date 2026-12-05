# 2026-12-05 — The scenes video page drops its repeats

From `UI-SPEC-buildpc.md` section 4, PR 1 of 3 (the sansale page and the Build PC page follow).

- **"Tên video" is "Tên nội bộ" and the title row is "Tiêu đề khi đăng"**, so the two are not confused.
- **The scene list head says "Cảnh tiêu đề + N cảnh"**, so the count no longer disagrees with the other lines.
- **"Mở tất cả" and "Thu gọn tất cả" are one button** that reads by whether every scene is open.
- **A scene row's status shows only a fault** ("N lỗi", "N cảnh báo"); no "Sẵn sàng" on a good one.
- **The "Kiểu video" switch is hidden when it cannot be used** (a locked video, or the page in view mode).

- **The publish state is said once**, in the header: the context card hides "Chưa đăng" and the progress line has no
  "Đăng" chip until the video is posted, scheduled or has a suggested time.
- **The scene count and the length are said once**, in the scene list's head; the render bar keeps the voice and the
  MP4's own length.
- **One main (orange) button**: "Tạo ảnh AI cho cảnh thiếu" while photos are missing, then "Render", then, with the
  MP4 current and the video not out, "Đăng bài / Thiết lập". "Xong" is a plain button.
- **The QC chip names its worst check** ("QC: <check> và N mục khác") instead of only counting.

Not in this PR: the merged "Thông tin" card (the context card and "Video này được làm như thế nào" stay two cards).
