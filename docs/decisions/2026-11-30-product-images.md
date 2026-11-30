# 2026-11-30 — The app keeps its own copy of a product's picture

Asked by a member with a spec for "Affiliate › Sản phẩm": show pictures, and keep showing them after the seller's CDN
link expires or refuses other sites.

## Decision

- **The worker downloads the picture a product already names** (the sheet's "Link ảnh", Shopee's API, a link a member
  pasted) and keeps it as WebP: 96px and 256px squares on white, and a large one (at most 1080px). It never opens a
  product page ("Shopee through its API, never by scraping" stands), and uses the same download rules as a pasted
  photo (public addresses, size limits).
- **`image_url` stays the source link**; articles, the Claude request and MCP read it as before.
- **At most 3 tries a link**, 10 minutes apart; pasting it again, or a new link from the sheet, starts over. The old
  copy stays until the new one is in.
- **A member may upload a photo** or remove it. A later link from the sheet replaces an upload.
- A picture never changes the approval. The files go with the product.

## Not done

- No picture in Shopee Affiliate's CSV or in "Nhập tay" before the product exists.
- "Tạo bài ảnh" still downloads from the source link, not from the kept copy.
