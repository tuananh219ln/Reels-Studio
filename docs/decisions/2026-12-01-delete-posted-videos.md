# 2026-12-01 — A posted video can be deleted, after the member confirms

Asked by the owner: a topic group cannot be deleted while it holds videos, and a posted video could not be deleted.
Replaces the "never deleted" rule for posted videos in
[2026-11-28-bulk-delete-videos](2026-11-28-bulk-delete-videos.md); the rest of that decision stands.

## Decision

- **A posted video may be deleted**, from the video's menu and in bulk. `POST /api/video-bulk/delete` no longer skips
  it, and `/delete/preview` counts it in `count` and again in `published`. `DELETE /api/videos/{id}` never refused one.
- **The member is asked first.** The dialog says that the posts stay on their platforms and that the app's records of
  them go with the video: post records, view numbers, stored comments and affiliate links, so reports built on them
  show less than before. In bulk, a choice holding a posted video asks to type the number, whatever its size.
- **Scheduled posts are not cancelled on Facebook.** Deleting only removes the app's records, and a Facebook post waits
  for its time on Facebook. Both dialogs say so and point to "Hủy hẹn"; the earlier text said the schedule was
  cancelled.
- **Unchanged:** only the maker deletes ([2026-11-09](2026-11-09-delete-by-maker.md)), a video holding a teammate's
  post, note or queue place is kept, and so is one a job holds.
- **Not done:** keeping the view numbers of a deleted video (a trash or an archive of its posts). A member who needs
  them moves the video to another group instead of deleting it.
