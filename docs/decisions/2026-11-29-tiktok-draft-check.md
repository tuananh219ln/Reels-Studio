# 2026-11-29 — A TikTok draft can be checked and sent again

Asked by the team, 2026-11-29: two drafts the app showed as sent (videos 540 and 541) were not to be found in TikTok,
and the TikTok choice was greyed out as "Đã đăng", so the publish card offered no way to send them again.

- **Cause:** the `tiktok_publish` job stops at `SEND_TO_USER_INBOX` and nothing reads the post again; the publish card
  treats a published TikTok post as done. Why those two drafts did not show up is not known.
- **"Kiểm tra TikTok"** (`POST /api/tiktok/posts/{id}/check`, the member who sent the post) asks TikTok once and says
  what it answered. It is one short read made in the request, not a job: the member waits for the words, and nothing is
  posted. A `FAILED` post is closed (`cancelled`, `published_at` kept), which lets TikTok be picked again. Every other
  answer changes nothing, `invalid_publish_id` included: TikTok forgetting a post does not say it never arrived.
- **"Gửi lại"** (drafts only, after a confirmation) sends a new draft through the usual publish endpoint. TikTok cannot
  tell whether a member sees a draft, so the member decides; the older post stays in the history. A direct post has no
  "Gửi lại": a second one would be public twice.
- **Narrows** the [2026-11-13 auto-post decision](2026-11-13-tiktok-auto-post.md): the sweep still ignores a post
  cancelled before TikTok took it, but one TikTok took and later failed (`cancelled` with `published_at`) blocks it, so
  a check never sends a video again by itself.
- **Also:** the publish card showed a TikTok post whose job failed as "Đang đăng…" for ever; it now shows the error with
  "Thử lại".
- **Rejected:** checking every draft by itself (TikTok's answer for a draft that arrived stays "in the inbox" until the
  member posts it, so a sweep would learn little and spend the rate limit); a column for TikTok's last answer (no
  screen needs it afterwards).
