# 2026-11-30 — A Shopee product's estimate caps Shopee's own commission and adds the shop's Xtra

Asked by a member while planning product-first affiliate work. The list ranked products by price × total rate, so a
2,500,000đ pot set at 12.5% showed 312,500đ an order and sat on top, although Shopee pays its own part only up to a cap.

## Decision

- **Estimate = min(price × (total − Xtra), 40,000đ) + price × Xtra** for a Shopee product
  (`affiliate.expected_commission`, and the same in SQL for the ranking). The cap
  (`affiliate.SHOPEE_COMMISSION_CAP`) is not read from Shopee, so it is changed in code if Shopee changes it. It
  matches Shopee Affiliate's "Chi tiết Hoa hồng Sản phẩm" page, seen 30/11/2026 on a 1,186,000đ cooker, row "Reels
  trên Facebook/Instagram": Xtra 2% (23,720đ) + Shopee 5% (40,000đ, "tối đa", of 59,300đ) = 63,720đ.
- **The shop's "Xtra" commission is not capped.**
- **`commission_rate` stays the total**; the new `xtra_rate` (migration 0145) is the part of it that is Xtra. **Null
  counts as no Xtra**, the lower estimate, and the list says "Chưa tách Xtra".
- **Filling in or changing only the Xtra keeps the approval** and asks no comment to be edited: it changes no rule and
  no link. Treating it like the other figures would have sent approved products back to draft and taken their links out
  of comments already live.
- A member fills it in on "Sửa", or in an optional "% Xtra" column of "Nhập file". Shopee's API search gives only the
  total, so a product found there starts without it.
- TikTok Shop's estimate is unchanged.

## Not done

- The figure is still an estimate for one order of one item; it is not what Shopee pays ("Doanh thu" reads that).
- The same page's other rows pay less ("Nội dung khác" 2.5%, Shopee Live and Video 0%). The estimate is for a
  Facebook or Instagram reel only, which is probably more than a photo post earns.
- The cap was seen on that one product page, not checked against Shopee's terms or other categories.
