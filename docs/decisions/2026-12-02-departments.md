# 2026-12-02 — Departments: the director runs a department of muse, each with two Pages

Asked by the owner: five Muse accounts work as the director's staff, each making videos and posting for two Pages, and
the director wants to see who does what. Chosen with the owner, step 1 of four (custom connection names and email,
"Giao việc", a Page-by-Page view with token and usage come after):

- **Two tiers, no head of department.** The director makes departments, adds members and gives them Pages; a member
  sees only their own card. `users.is_director` (migration 0154) is set by `python -m reels_api set-director <email>`,
  never from the web, and never against production by an agent. `users.department_id` puts a member in one department
  at most; deleting the department leaves its members, Pages and videos as they are.
- **Two Pages a member.** A member of a department owns at most `departments.PAGE_LIMIT` (2) Pages, checked when the
  director gives one and on "Nhận Page này". A member of no department is not limited. "Owns" is `fanpages.owner_id`, so
  nothing about posting or the Page's queue changes.
- **The director gives only Pages nobody owns** (widened to his own Pages and recall by
  [2026-12-02-director-moves-pages](2026-12-02-director-moves-pages.md)). A Page that has an owner is not moved: its Shopee and TikTok accounts
  are the owner's. The owner lets go of it first.
- **The review gate stays off** ([2026-11-27](2026-11-27-review-gate-off.md)); this adds no approver. Where a video
  stands is read from what exists (its MP4 and its posts), as on the other pages.
- **Menu "Muse"** shows for the director and for members of a department.
