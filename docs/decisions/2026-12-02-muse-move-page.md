# 2026-12-02 — A Page moves straight between members, and Page boxes can be dragged

The two optional items left open in [2026-12-02-muse-org-chart](2026-12-02-muse-org-chart.md) and the "no way for a
member to hand a Page to another member directly" of [2026-12-02-director-moves-pages](2026-12-02-director-moves-pages.md).
Nothing in them is reversed: give and recall behave as before (a give still refuses a Page of another member, 409
`page_has_owner`).

## Decision

- **Move** (`POST /api/departments/{id}/members/{holder}/pages/{page}/move`, body `{to_user_id}`): the director moves a
  Page from the member who holds it to another member of the same department. Refused with 409 `page_not_of_member`
  (not the holder's), `same_member`, `page_limit` (the target already has 2), 404 `member_not_found` (outside the
  department), 403 for anyone but the director.
- **Same hand-over as a give or recall** (`departments.hand_page`): token, group, times, comment sets, Instagram and logo
  stay; the old holder's Shopee, TikTok and YouTube links on the Page are cleared; posts and queue untouched; the
  product rule of 2026-11-30 applies with no exception. **One** `edit_logs` entry (`{owner: {old: member, new: member}}`),
  not a recall plus a give.
- **Confirmation first**: `GET .../handover?to=<member>` gives the same preview as for a give, from the holder to the
  target.
- **Screen**: in the chart, the "⋯" of a Page box lists "Thu hồi" and "Chuyển cho <member>" for each other member with
  room. A Page box (a member's, or one under "Page của giám đốc chưa giao") can also be dragged onto a free "Gán Page"
  slot of a seat; the drop opens the same confirmation (give if the director held it, move if a member did) and nothing
  changes until it is confirmed. The menu is the way on touch and keyboard; drag is the shortcut.

## Not done

- Dragging a member's Page onto the director's box to recall it (use "Thu hồi").
- A drag test in E2E: the API rules are tested; the drag itself needs a person to try it in the browser.
