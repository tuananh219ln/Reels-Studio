# 2026-12-09 — Review đơn làm được từ sản phẩm tự điền

Asked by the owner: Build PC already lets a part's product be typed in, so "Tạo Review đơn" must not force a pick from the
approved Shopee stock either.

## Decision

- The dialog has a switch, **Chọn từ kho** / **Tự điền**. Typed in: product name, deal price, topic group (a stock product
  brings its own group, a typed one has none) and an optional affiliate link. The reference price and the display name work as before.
- `POST /api/videos` (`kind: "sansale-review"`) takes `manual: {name, price, url}` and `knowledge_topic_id` instead of
  `product_id`. `product_id` still wins when both are sent. Same checks as a stock review: deal price below the reference price,
  display name for a name with `|` or over 40 characters, a valid http(s) link.
- A typed-in review has no stock entry: no `VideoAffiliateProduct`, no `photo` (the member adds pictures on the video page, as
  for any review without one) and the link goes in `episode.buy_link`, which the pinned comment already reads, as for a typed-in
  Build PC part.
- Not here: saving the typed product into the stock, or a shop name for it (the shop box on the page can still be filled).
