# 2026-11-30 — Videos and photo posts start from a product, asked of the member's assistant

Asked by a member (their SOP starts from a product list): until now content was made first and products attached last.
The member works with Claude; Muse still builds videos outside the Studio and uploads them.

## Decision

- **Each product shows what was made from it**, apart for videos and photo posts: none, draft, scheduled, published
  (`product_content.states`; a queued video counts as scheduled).
- **"Ready" for content**: an approved Shopee product still meeting the rules, with an affiliate link, whose sheet note
  holds no "TREO"/"BỎ" and which has no link waiting for confirmation. **"Việc cần làm"** on "Sản phẩm" and
  `list_affiliate_products(todo="video"|"photo")` list the member's own ready products with none of that kind, highest
  commission first.
- **One video and one photo post per product**; another photo post is made only when asked again.
- **"Tạo bài ảnh"** (and MCP `create_product_article`) drafts an article of the new kind **"Sản phẩm"** (migration
  0147): the product attached, the comment opening "🛒 Link sản phẩm:", the caption from the sheet's hook and up to
  three benefits plus the product's own price, sales and stars, and its photo as an "Ảnh ghép" (plain when the words do
  not fit). **No caption without a hook and a benefit**: nothing is made up, the member or their assistant writes it. No
  AI cost. The SOP's "Link mua ở bình luận đầu tiên" line is left out: the app adds its own.
- **Ticked products make one post each** ("Tạo bài ảnh (N)", at most 20 a press, one request after another); never one
  post of several products.
- **MCP `set_article_products`** attaches products to an article, through the web's own route.
- **The web cannot call an assistant**, so ticked products give a copied request for Claude ("Sao chép lệnh làm video
  cho Claude"). The assistant builds the video in the Studio as before; a video built outside is uploaded and gets the
  product before approval.
- Asked of the assistant, not enforced: say only what the product's data says, post only when asked, and keep a
  product's video and photo post more than two hours apart (the app asks again when an article is posted near a reel).

## Not done

- No queue of requests the assistant reads by itself, and no automatic time slot for photo posts.
- A product attached to a video by hand counts as having a video, whatever the video is about.
