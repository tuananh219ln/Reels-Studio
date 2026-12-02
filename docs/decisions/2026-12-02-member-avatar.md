# 2026-12-02 — The director edits the name and picture of a member, and of themself

Asked by the owner on /muse: a way to change the picture of a member, and the director's own, from the "⋯" button, with
the name editable in the same box. Until now a member's avatar was only the initial of their name.

## Decision

- **Who**: only the director (`current_director`, 403 otherwise), for a member of the department they open (404
  `member_not_found` otherwise) or for themself (the `user_id` of their own account). A member does not change their own
  picture here (they can already rename themself with `PATCH /api/me`).
- **Where**: "Sửa tên và ảnh" in the "⋯" of a chair, of a list card, and of the director's box. One box: the name, "Chọn ảnh
  từ máy", "Bỏ ảnh", then "Lưu" (name first, then the picture).
- **Storage**: `users.avatar_key` (migration 0158). The upload (JPG, PNG or WebP, at most 5 MB, decoded fully and refused
  if a bomb) is cut to the middle square and kept as a 256 px JPEG (`avatars.save`); a new one deletes the old file.
  `GET /api/avatars/{user_id}` serves it to any logged-in member, cached a day; `avatar_url` carries a version that
  changes with each new picture.
- **Shown everywhere a member has an avatar**: the header, "Người dùng", "Đang ở đây" on a video, /muse. With no picture
  (or one that cannot load) the initial shows as before.
- **The Muse assistant has its own picture**: the director's "Trợ lý riêng" box on the chart shows `users.assistant_avatar_key`
  (same migration 0158; a robot icon when none), changed from the box's "⋯" › "Đổi ảnh trợ lý" (`POST/DELETE
  .../members/{user}/assistant-avatar`, served by `GET /api/avatars/{user}/assistant`). It hangs on the user, not on the
  Muse connection, so reconnecting Muse keeps it. Only the director's box has a screen for it; the API takes any member.
- **Paste** (added after the first version): besides "Chọn ảnh từ máy", "Dán ảnh hoặc link" (and Ctrl+V in the box) takes a
  picture copied to the clipboard, or a copied web link. A link goes to `POST .../avatar/link` and
  `.../assistant-avatar/link` (`{url}`), which fetch it with `remote_media.download` (public addresses only, size limits,
  the same as a scene's link); a link that is a video or cannot be opened is 400 (`avatar_link_not_photo`,
  `avatar_link_failed`). The picture is then cut and kept like an uploaded one.
- **Name**: `PATCH /api/departments/{id}/members/{user}` with `clean_name` (1 to 60 characters, 422 otherwise); the
  initial follows the name.

## Not done

- A member changing their own picture; the director changing the picture of a user outside the department.
- No log entry for a change of name or picture.
- No E2E for the box: the rules are tested in the API; the file chooser needs a person to try it.
