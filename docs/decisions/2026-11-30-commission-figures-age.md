# 2026-11-30 — The estimate is shown in two parts, with the age of its figures

Asked by a member with a spec for "Affiliate › Sản phẩm". Its new columns (rates in basis points, caps per product, a
stored estimate) were not taken: the [capped estimate](2026-11-30-shopee-commission-cap.md) stays as it is.

## Decision

- **Each row shows Shopee's part and the shop's Xtra in money** (`affiliate.commission_parts`, adding up to the
  estimate), the price it is counted on, and how long ago the figures were written.
- **`commission_updated_at`** (migration 0148) moves when price, rate or Xtra changes, whoever writes it, and when
  Shopee's API reads the product. A sheet reading that finds the same figures does not move it: it confirms nothing
  against Shopee. Products already there take the day they were added.
- **Older than 7 days reads "Nên kiểm tra lại"**: a hint, nothing is changed or unapproved.

## Not done

- No default commission rate per group: every way of adding a product already requires its rate.
- A member cannot mark figures as checked without changing one.
