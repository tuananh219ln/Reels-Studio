# Article post and reel on one Page: 30 minutes apart, not 2 hours

Date: 2026-12-02. Changes the "within two hours of a reel" rule in [decisions.md](../decisions.md) (article posting).

- A member asked to schedule an article post 1 hour, even 30 minutes, from a reel of the same Page; the 2-hour
  window made "Đăng" ask for confirmation every time.
- `article_posts.REEL_GAP` is now 30 minutes: only a post closer than that to a scheduled reel of the Page asks first.
- Reels of one Page already use a 30-minute gap (`page_queue.SLOT_GAP`), so the two now match.
