# 2026-11-30 — A Page only takes the products of its owner's stock

Asked by a member planning product-first affiliate work: each member's products ("kho") are posted on their own Pages,
because a product's saved link earns the member who added it, and attaching a teammate's one moved the commission to
the wrong person and mixed the two stocks' numbers.

**Replaces** in [2026-11-09-affiliate-screen-ownership](2026-11-09-affiliate-screen-ownership.md) "Whose commission is
said, never refused" and "attaching a teammate's product to a teammate's video stays allowed", and in its MCP point
"Attaching a teammate's product stays allowed, as on the screen". **Narrows** in
[2026-11-25-group-owner-adds-products](2026-11-25-group-owner-adds-products.md) "“Tôi thêm / Cả đội” is gone from
“Sản phẩm”": the list gets "Kho của".

## Decision

- **A product's stock is its `created_by_id`**; a Page's owner is `fanpages.owner_id`. No new table. A Shopee product
  fits a Page only when both are the same member; **a Page nobody owns takes none**. TikTok Shop products go in no
  comment and are not checked. **No exception for a Page with its own Shopee account**, although its link would earn the
  owner: the rule is about whose stock is posted.
- **Refused** (409 `product_owner_mismatch`, `product_owners.py`): posting a video or an article to the Page, adding a
  video to its queue (409 `not_queueable`, and the worker leaves a queued one waiting with the reason), attaching a
  product to a video or article that is on or waits for such a Page, and adding such a product to the Page's comment set.
  A video marked "Đã dán link tay" is left alone: the app writes none of its comments.
- **Not at attach time otherwise**: a video or article with no Page yet takes any product; posting is where it is
  checked.
- **The comment writer leaves such a product out** (`affiliate.may_carry`, and for sets `aff_sets`), so posts scheduled
  before this rule go up without that link. **A comment already up keeps its links**: the app never takes one off.
- **Pickers offer the member's own products** (video page, "Video đã đăng", article), as a member posts only to their
  own Pages (2026-11-09).
- **"Sản phẩm" has "Kho của"** (mine, a teammate's, all): mine once I have a product there; counts and the CSV follow it.
- **What already breaks the rule is listed** on Affiliate (`GET /api/affiliate-products/owner-mismatches`): open posts
  and queued videos. Nothing is detached by itself.

## Not done

- A comment set's line already up is kept by its link: if a teammate later changes that product's link, the next edit
  of the set comment drops the line.
- A product cannot be moved to another member's stock: its right owner adds it, and the other row is deleted.
- "Thử lại" of a publish job made before this rule is not refused; the comment still leaves the link out.
- Only an administrator changing a Page's owner (asked with this) is not built.
