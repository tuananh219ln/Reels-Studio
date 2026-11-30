# 2026-11-30 — Product data is cleaned as it is read; odd prices and approval rules stay

Asked by a member with a spec for "Affiliate › Sản phẩm" (paging, pictures, commission, odd prices, statuses, cleaner
data). Checking it against the code and the live list showed points that did not hold or reversed a decision; the member
settled them.

## Decision

- **Odd prices are kept** (108.001đ, 144.999đ, 93.247đ). The spec read them as prices worked back from the commission and
  asked to round them to the nearest 1.000đ. No code works a price back: it is read from the sheet, Shopee's file or its
  API, and a round commission is only the estimate rounded (144.999 × 10% = 14.499,9 → 14.500đ). Nothing is rounded and
  no price is inferred.
- **A price or a count reads "120,000" as 120000** (`affiliate.money`); it was read as 120. A rate keeps the comma as
  its decimal mark.
- **Approval is unchanged**: a product with no saved link may be approved (a Page with its own Shopee account makes the
  link, [2026-11-03](../decisions.md)), and an approved one keeps its approval when its price changes
  ([sheet sync](2026-11-30-sheet-sync.md), [commission](2026-11-30-shopee-commission-cap.md)).
- **The estimate is unchanged**: Shopee's part capped at 40.000đ, the Xtra not capped.
- **A sheet's "Shop" cell is split** into the name, the type and a remark (after " — ", or a bracket about the type); the
  remark joins the product's note. A new shop type **"Chưa rõ loại shop"** (`unknown`, Shopee only) is what a sheet with
  no bracket, an import file and a pasted link give; "Shop thường" now means somebody, or Shopee's API, said so. A name
  holding "Mall" under another type is flagged, not changed.
- **No migration**: the dirty names come from sheets, and the next reading (at most 30 minutes) rewrites them.

## Not done

- Price ranges (lowest, highest, which one counts) and keeping the price as written: not asked once odd prices were kept.
- A product no longer in its sheet keeps its old shop name until someone edits it.
