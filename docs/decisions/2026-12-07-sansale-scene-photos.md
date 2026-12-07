# Săn Sale: a picture per scene, and features that keep their voice when moved (2026-12-07)

Step 1 (data and render) of the owner's "trang video Săn Sale, phương án 2" spec.

- **Features have ids** (`features[].id`). Voice lines and made voices are keyed `f:<id>`, so reordering no longer
  turns voices into "chưa tạo". A change naming `f1…f3` (the MCP voice tool) is translated. Migration 0164 keys what is
  stored.
- **`feature_mode`.** `legacy` (everything made before) renders as before, over the product's picture, and keeps its
  last render's fingerprint: ids, search words and `legacy` are left out of it. `own_photo` (new sets of features, or
  once any feature gets a picture) shows each feature's own picture whole, or its words alone, 1.5 times as large.
- **The member's pictures** (`photo_media`, `features[].photo_media`) are listed in `videos.sansale["photos"]` and kept
  in the video's folder; no new table. Under 400 px on the short side or over 10 MB is refused; under 800 px and stock
  sites warn.
- **"Thêm vào album của sản phẩm"**: a product has one picture and no album, so the copy goes to "Kho tư liệu", folder
  `San pham/<product name>`. The product's own picture is not changed.
- The progress board shows the main picture only in `own_photo` episodes or with an own main picture, so old episodes
  look as they did.
- In an `own_photo` scene the big words come in at frame 10 with the "ting" (legacy: 34): a words-only scene must not
  start empty for a second.
