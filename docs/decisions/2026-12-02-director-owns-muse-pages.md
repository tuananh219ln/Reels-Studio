# 2026-12-02 — A muse's Page carries the director's stock and accounts, and the director acts on it as its owner

Asked by the owner: the members of a department are virtual (muse), the director is the real person, so the commission
must come to the director and the director must be able to do on a muse's Page what its owner does.

**Replaces** "No exception" and the "Cleared" accounts of [director-moves-pages](2026-12-02-director-moves-pages.md), and
narrows [product-owner-per-page](2026-11-30-product-owner-per-page.md): a Page still takes only one stock, but the
stock of a muse's Page is the director's.

## Decision

- **Stock owner** (`stock_owner.py`): for a member of a department it is the department's director
  (`departments.created_by_id`); for anyone else, themself. A Page's stock owner is its owner's. `affiliate.of_owner`,
  `product_owners` (refusals and the "owner-mismatches" list), the Page's Shopee, TikTok and YouTube accounts
  (`affiliate.page_account`, the TikTok and YouTube auto jobs, `/fanpages`) all compare with it, so the director's
  products and accounts fit a muse's Page, a muse's own product counts as the director's, and a stranger's does not.
- **The director acts as owner** of every Page owned by a member of their department (`stock_owner.may_act`): posting
  and queueing (`ensure_page_owner`), taking a post down, the Page's queue, and the owner-only settings on /fanpages
  (accounts, auto-post modes). `owner_id` still names the muse; nothing is shared or duplicated.
- **Giving and recalling a Page** no longer clears the Shopee, TikTok and YouTube links (nor `youtube_auto`) while the
  stock owner stays the same, which is always so between the director and his own department. They are cleared only when
  the stock owner would change. The confirmation lists them only then, and lists as "affected" the products that are not
  the new stock owner's.
- **Outside a department nothing changes**: owner = stock owner, and the director has no rights on such a Page.

## Not done

- The lists that offer "my Pages" were widened in a follow-up (`stock_owner.acts_on`): the director now sees a muse's Page in
  the queue's automatic Page choice, the Page a post is recorded on, "my groups", the comment lists and tracker, and the
  Telegram day summary and low-queue notice. A muse's broken-token and spam-block notices go to the director, who is the
  one who reads Telegram. `auto_approve` still picks the maker's own Pages (a muse's video goes to the muse's Page).
- A member who leaves a department, or moves to another, changes the stock owner of their Pages and products without
  anything being cleared or listed; a person checks the "owner-mismatches" list.
- Run in CI only: this machine has no Postgres, so the new and changed tests were written but not run here.
