# 2026-12-02 — /muse for the director is a chart of the department, seen from above

Asked by the owner ([#449](https://github.com/tuananh219ln/Reels-Studio/issues/449)): the director was nowhere on the
screen, "Tạo phòng" was the loudest button although the department existed, and every card carried three blocks of
numbers. Builds on [2026-12-02-departments](2026-12-02-departments.md) and
[2026-12-02-director-moves-pages](2026-12-02-director-moves-pages.md); nothing in them is reversed.

## Decision

- **Three views, one switch.** `Sơ đồ` (the chart, director only, from 768px up), `Danh sách` (the cards that were there,
  tidied) and `Theo Page` (the Page map, unchanged). Under 768px the chart is not offered and the list shows. A member
  sees the list and the Page map only, with "Giám đốc: <name>" under the department name.
- **The chart**: the director's box on top with their own assistant (their newest Muse connection, "+N" for more), a
  branch to one chair per member, two Page boxes under each chair, a dashed empty chair for each seat left. A chair
  shows the connection state (not connected / connected and last used / expired), one line "X làm · Y hẹn · Z đăng" and
  the tasks line only when it is not all zero.
- **Seats**: `departments.seats` (migration 0157), five at first, set by the director from 1 (or the people sitting) to
  20 (`PUT /api/departments/{id}/seats`). A department with every seat taken adds no member (409 `seats_full`).
- **Totals over the department** (director only, API `totals`): members of seats; members with a Muse connection not
  yet expired of members; Pages given of (the director's active Pages plus Pages given); videos posted in the last 7
  days by the director and the members (`publications` of a video, `published`, `published_at`).
- **"Page của giám đốc chưa giao"**: the director's active Pages, each with "Giao cho…" over the members who have
  room. It goes through the same confirmation as "Gán Page" ([director-moves-pages](2026-12-02-director-moves-pages.md)).
- **"Tạo phòng"** is the main button only while there is no department; after, it is in the "⋯" menu. "Bớt khỏi phòng"
  is in the "⋯" menu of a card or chair and asks first.

## Not done

- Dragging a Page box onto a chair's "Gán Page" slot (optional in the request).
- Moving a Page from one member straight to another: recall, then give.
- The director's own "Muse" connection is read by `app == "Muse"`; other assistants of the director are not drawn.
