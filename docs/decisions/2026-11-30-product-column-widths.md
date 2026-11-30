# 2026-11-30 — The product table's columns are dragged wider or narrower

Asked by a member: "Sản phẩm" stretched to about 1100 px on a wide window, so the table was about 1880 px long and had
to be scrolled sideways.

- The member **drags the right edge of a header** to size its column. Every column but the checkboxes and the row
  actions; at least **60 px**, "Sản phẩm" at least **200 px**.
- The widths are **kept in the browser** (`affiliate.products.colWidths`), not on the account. "Đặt lại độ rộng cột"
  shows once a column differs from its default.
- **Default widths** (px): checkboxes 48, Sản phẩm 270, Sao / đã bán 110, Hoa hồng ước tính 160, Trạng thái 150, Link
  112, actions 188: 1038 in all, which fits a 1366 px window with the 240 px menu open. The request's 420 px for
  "Sản phẩm" added up to 1170 and would still have scrolled there; fitting won.
- A wider window **does not stretch the columns**: the spare width is one empty column before the actions
  (`fillColumn`), so a dragged edge stays under the pointer.
- No new library: `useResizableColumns` and `ResizableTitle` in `web/`, ready for another table under its own key.
- Mouse, pen and touch only; the handle has no keyboard control.
