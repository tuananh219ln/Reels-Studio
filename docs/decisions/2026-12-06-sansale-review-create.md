# 2026-12-06 — "Tạo video Review": a review is made from a stock product, in the app

Asked by the owner after [the review render](2026-12-06-sansale-review-render.md): until now a review video could only be made
by posting its whole episode to `POST /api/videos` (no screen did).

## Decision

- **A button "Tạo Review đơn" on the Video page** (not "Tạo video Review": the e2e tests find "Tạo video" by name) opens a dialog: a product of the approved Shopee stock, the reference
  price of another shop, and the name shown in the video. It makes the video and goes to its page.
- **The api fills the episode in** (`sansale_review.episode_for_product`): `photo` (the product's picture, when it has one),
  the deal price (the product's), the reference price (the dialog's, which must be above the deal price), a first draft of the
  hook, specs and captions, the look (`aurora`, the template's own review look, ending on `cta`), and the product's
  affiliate link on the video. `POST /api/videos` takes `kind: "sansale-review"`, `product_id`, `reference_price`, optional
  `look` and `display_name`; an `episode` in the body still works for the API.
- **The display name is required** when the product's name has `|` or is over 40 characters (as for a Build PC part): 422
  saying so, and the dialog locks its button with the reason.
- **The review's own texts start empty**: pros, cons and "hợp với" are left for the member (the page lists them as "còn ô
  trống" and the render refuses until they are filled: 409 `sansale_blocked`); the score starts empty (`null`, "Chưa có điểm",
  blocking like the texts). No AI writes them yet (a later PR, as for Build PC).
- **The look of a new review differs from the member's latest review** (colour set and styles, the outro apart), aurora
  when they have none; `look` in the body still wins.
- **Picking another look on a review keeps its `cta` outro**: the ten looks' own outros (teaser, poll) need a next part a
  review does not have.
- **Not here**: choosing the look in the dialog (the page's "Đổi mẫu" does it), a product photo for a review made through
  the API, the "Đăng bài" step.
