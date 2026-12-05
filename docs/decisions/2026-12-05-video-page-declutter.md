# 2026-12-05 — The scenes video page drops its repeats

From `UI-SPEC-buildpc.md` section 4, PR 1 of 3 (the sansale page and the Build PC page follow).

- **"Tên video" is "Tên nội bộ" and the title row is "Tiêu đề khi đăng"**, so the two are not confused.
- **The scene list head says "Cảnh tiêu đề + N cảnh"**, so the count no longer disagrees with the other lines.
- **"Mở tất cả" and "Thu gọn tất cả" are one button** that reads by whether every scene is open.
- **A scene row's status shows only a fault** ("N lỗi", "N cảnh báo"); no "Sẵn sàng" on a good one.
- **The "Kiểu video" switch is hidden when it cannot be used** (a locked video, or the page in view mode).

Not in this PR: the publish state and the length shown once each, the single main button, the QC box that names its
items, and the merged "Thông tin" card. They change the page header and need a render check by a person.
