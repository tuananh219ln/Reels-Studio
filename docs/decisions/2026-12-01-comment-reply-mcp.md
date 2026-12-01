# 2026-12-01 — An assistant replies to visitors' comments as the Page

Asked with the spec "Trả lời bình luận Facebook trong Reels Studio": the member's Claude drafts replies, the member
approves them in the chat, and one MCP tool (`reply_comment`) sends each.

**Reverses** in [2026-11-10-drop-comments-page-and-menu-groups](2026-11-10-drop-comments-page-and-menu-groups.md) "The
worker sends nothing to Facebook for a visitor's comment any more", for replies sent through MCP only. The "Bình luận"
page stays gone, and the app still hides and deletes no comment. **Narrows** "a request never calls Facebook"
(2026-11-03): this one request does.

## Decision

- **In the request, not a job.** One `POST /{comment_id}/comments`: the assistant needs the result at once, and the
  one worker may be busy rendering for minutes.
- **Public replies only, under posts the app made, by the Page's owner** (`reels:publish`). Not found and not theirs
  answer the same. Posts typed on the Page by hand are not read, so they cannot be replied to.
- **One reply a comment**, `force` for another; the columns hold the latest. A comment already answered on Facebook
  also needs `force`.
- **No new reply columns**: `page_comments` already had them from the old page (`reply_id`, `reply_text`,
  `reply_sent_at`, `error`, `handled_by_id`); only `replied_by` is added. The spec's names were `reply_fb_id`,
  `reply_message`, `replied_at`, `reply_error`, and `fb_comment_id` is `remote_id`.
- **Never sent twice**, as before: the call is committed under the Page's row lock before Facebook is asked, and a lost
  answer is looked for on Facebook first.
- **Limits on the server**, from `comment_reply_log`: 30 replies an hour on a Page, 10 s apart, one link 5 times an
  hour (all three env settings), the group's banned words, and 24 hours of silence on a Page after Facebook's #368,
  told to the owner on Telegram.
- **A teammate's saved product link is refused** (`product_owner_mismatch`), keeping
  [2026-11-30-product-owner-per-page](2026-11-30-product-owner-per-page.md).
- **Facebook's #100 closes a comment only while the token still reads the post**, as it also answers 100 for what a
  token may not read.

## Not done

- Private Messenger replies, hiding or deleting, automatic replies by keyword, a screen on the web.
- Facebook gives no time for its own call limit: `retry_at` is a guess of one hour.
- A link the app makes per Page with a Shopee account is not saved on the product, so its owner is not checked.
