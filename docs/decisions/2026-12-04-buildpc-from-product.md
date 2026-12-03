# 2026-12-04 — A Build PC episode can be made from a product of the Shopee stock

Asked by the owner: the product of an episode should be one already in the team's Shopee stock ("kho Shopee PC"), not
typed again.

## Decision

- **"Tạo tập Build PC"** has an optional "Sản phẩm trong kho (Shopee)" box: it searches the approved Shopee products of
  `/affiliate/page` by name (everyone's stock, `owner=all`). Choosing one fills the product's name (cut to 40
  characters), a brand guessed from its first word (editable), and its price as the deal price.
- **`POST /api/videos` takes `product_id`** for a "buildpc" video (`buildpc_product.py`): the product must exist, be
  approved and still meet the rules (`affiliate.usable`) and be on the video's platform, else 404 `product_not_found`,
  409 `product_not_approved` or 409 `wrong_platform` and no video is made. It is attached as for any video (its link goes
  in the comment) and its picture (the stored "large" copy) becomes the photo of every scene that shows one
  (`buildpc_scenes.NEEDS_PHOTO`). A product with no stored picture yet leaves those scenes empty.
- **Not taken from the stock**: the reference prices (the stock holds one price), the features and the zoom areas. They
  stay for the member until a Claude-written script fills them (not decided yet).

## Not done

- Claude writing the features and narration from the product.
- A product's own category or part (CPU, GPU, ...) is not mapped to "Linh kiện của tập".
