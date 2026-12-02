# 2026-11-30 — The product table is read a page at a time

Asked by a member with a spec for "Affiliate › Sản phẩm": the table must hold some thousands of rows.

## Decision

- **`GET /api/affiliate-products/page`** gives the table 20, 50 or 100 rows; the tabs' counts, "sẵn sàng dùng trong
  bình luận", the stocks and the categories are counted on everything the filters match. Every order ends on the id.
  The old list stays for pickers, the board ("Quy trình"), the CSV and MCP.
- **The rows are narrowed in Python** after one query, so approval rules live in one place; fine for the team's few
  thousand rows.
- **Filters, tab, order and page are in the address; the page size in the browser.**
- **Ticking is per page**; "Chọn tất cả N món khớp bộ lọc" sends the filters, not ids. A deletion by filter sends the
  number seen and is refused when it changed; from 20 the number is typed
  (as [videos](2026-11-28-bulk-delete-videos.md)).
- **A bulk deletion takes only my own products.** It deleted teammates' too, against
  [2026-11-09](2026-11-09-delete-by-maker.md): a bug, fixed here.
- **Tabs and status words**: "Cần điền thông tin" (stars, sales or a price missing or under the bar, as before plus
  the price), "Chờ duyệt" (every other draft, and a row's status instead of "Nháp"), "Đã duyệt". A missing link does not
  hold a product back ([cleanup](2026-11-30-product-data-cleanup.md): approval unchanged).
- **"Duyệt tất cả món đã có link"** approves the drafts with a saved link that meet the rules, after asking.

## Not done

- The board is not paged: it reads the whole list.
