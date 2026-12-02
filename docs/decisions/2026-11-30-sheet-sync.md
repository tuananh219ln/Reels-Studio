# 2026-11-30 — Products are read from each member's private Google Sheet, one way

Asked by a member planning product-first affiliate work (their SOP keeps products in a Google Sheet). Prices and rates
change often, so exporting and uploading a file each time was too much work.

## Decision

- **A team service account reads private sheets**, read only (`spreadsheets.readonly`). A member shares their sheet with
  its address as Viewer; nobody makes a sheet public or connects their Google account. The key is the server's
  `GOOGLE_SERVICE_ACCOUNT_JSON`. The JWT is signed with `cryptography`, already a dependency; no Google library.
  (2026-11-16 refused a service account for narration as "nothing the team needs"; this is a need.)
- **One sheet per member, a sheet is one member's** (unique both ways), because the account can read every sheet shared
  with it: without that, a member could paste a teammate's link and pull it into their own stock. The first to connect a
  sheet holds it.
- **One way, sheet to app.** Nothing is written to the sheet. The worker reads when asked and every 30 minutes; no
  request calls Google.
- **Rows match by `Sub_id2` inside the member's stock**; a product listed before (same Shopee item, chosen group) takes
  the code. Of rows with one code the bottom one counts. A row with no affiliate link is passed over. Deleting a row
  deletes nothing.
- **Figures follow the sheet** (an empty figure keeps the app's; the note, hook and benefits follow it even emptied).
  New products are drafts; an approved one keeps its approval while it meets the rules.
- **A different affiliate link, or another item under the same code, waits for the owner** ("Đổi link" / "Giữ link cũ"):
  comments already up follow a product's link, so one wrong cell must not rewrite them.
- **Sub ids hold letters and digits only** (Shopee joins them with "-"). The Custom Link Excel file of a product with
  codes puts `Sub_id1`, `Sub_id2` and the Page `p<page>` in `Sub_id3`, changing
  [2026-11-24-custom-link-excel](2026-11-24-custom-link-excel.md) ("Sub_id1 = p{fanpage_id}") for those products; others
  keep it. Reading orders already looks for `p<page>` in any place.
- A note holding "TREO" or "BỎ" in capitals marks the product "Không làm bài".

## Not done

- Writing statuses, post links or dates back to the sheet (needs the share raised to Editor).
- Uploading the sheet as a file: "Nhập file" still takes only Shopee's file.
- The Chrome extension still converts with the Page's sub id alone, in the first place.
- The E2E suite has no Google account, so the screen is covered by hand only; the api tests cover the sync.
