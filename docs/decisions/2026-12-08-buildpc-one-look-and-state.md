# Build PC: one look for the whole PC, and the real state of each episode (2026-12-08)

From the backlog (#505).

- **One look per PC.** "Tạo tập" now keeps the look of the episode before (colour set, the four styles, the transition,
  copied as stored, so a look the member changed on the video page carries on). Episode 1 takes Mẫu 01. "Khác tập trước"
  (`different_look`) and "Chọn mẫu khác" (`look`) stay as options. This reverses the default of
  [the Build PC page decision](2026-12-05-sansale-buildpc-page.md) ("a look that differs from the episode before"), at the
  owner's request in the backlog; the test that asserted the old default now asserts the new one.
- **The list says what is true of each episode:** Đã/Chưa render, "MP4 cũ" (data changed since the render), "Giá quá 24
  giờ", "Thiếu tiêu đề", "Đã đăng" (a published or scheduled post), from the same checks as the video page. The row shows
  the episode's `shortName` instead of the stock's long product name.
