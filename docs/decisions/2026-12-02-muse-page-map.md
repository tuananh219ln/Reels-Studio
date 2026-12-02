# 2026-12-02 — The Page map and Muse's share, read from what exists

Asked by the owner (step 4 of [departments](2026-12-02-departments.md)): see the department by Page, with each Page's
token and "% sử dụng muse".

- **A second view on /muse, "Theo Page"**: one row per Page a member of the department owns. Nothing new is stored: the
  token state is the last check (`check_error`, `checked_at`), the group is the Page's `knowledge_topic_id`, the queue is
  `page_queue_items`, and "Hôm nay" is the Page's `published` and `scheduled` publications of today in Vietnam time over
  its posting times (`page_queue.post_times`). A Page with no times has no percentage ("Chưa đặt giờ đăng"). The director
  reads every Page of the department; a member reads their own.
- **"% sử dụng muse" is two numbers, both read, neither a quota.** The Page's slots taken today, above; and per member, of the
  videos they made in the last 30 days, how many Muse made (`videos.assistant_app = "Muse"`). The limit of Meta's own plan
  (calls or tokens Muse used) is not known to the app, which reads nothing from Meta about it, so it is not shown.
- **The token is shown as a state, never the token.** Pages' tokens stay encrypted and are never sent back (AGENTS.md).
