# 2026-12-02 — The director moves his own Pages to a member, and takes them back

Asked by the owner: all six Pages of the director (the "Trang của tôi" list) already have an owner, so "Gán Page" on /muse
offered none, and nothing let him hand a Page to a muse. **Widens** "The director gives only Pages nobody owns" in
[2026-12-02-departments](2026-12-02-departments.md).

## Decision

- **Give**: the director gives a member a Page that is **his own or nobody's**. A Page of another member, or of someone
  outside the department, is not moved (409 `page_has_owner`): the director recalls it first.
- **Recall** ("Thu hồi", `DELETE .../members/{id}/pages/{page}`): a Page the member owns goes back to the director.
- **Limits stay**: 2 Pages a member, checked in the API on every give (`ensure_room_for_page`). Only the director
  (`current_director`, 403 otherwise), and only for members of the department he opens (404 `member_not_found`).
- **Confirmation first** (`GET .../handover`): what goes with the Page, what stays, what is cleared, and the videos
  affected by the product rule below. The web asks before every give and recall.
- **Stays with the Page**: Facebook token, topic group, posting times, comment sets, Instagram link, brand logo, and
  its open posts and queued videos (their time is untouched; the posts keep their `created_by_id`).
- **Cleared**: the old owner's Shopee account, TikTok account and YouTube channel on the Page, and `youtube_auto`. Every
  post path checks these against the Page's owner (`affiliate.page_account`, the TikTok and YouTube jobs, the owner-only
  screens of /fanpages), so kept they would only sit dead and hidden from the new owner; they follow the same rule as
  handing on a disabled member's Pages (`routes_users._hand_on`, which clears the Shopee one). **This differs from the
  request's "keep TikTok/YouTube links"**: Instagram, which is read from the Facebook Page itself, is kept; the new
  owner picks their own TikTok and YouTube.
- **Affiliate products: no exception.** [2026-11-30](2026-11-30-product-owner-per-page.md) says a Page takes only its
  owner's stock and allows no exception, so a product of the director on a muse's Page is a mismatch like any other:
  the comment writer leaves its link out (a post still goes out on time), a queued video waits with the reason, and
  "owner-mismatches" on Affiliate lists it. A link's commission follows the product's stock (`created_by_id`), so the
  director's product never earns the muse. The confirmation lists the videos and articles affected. Letting the
  director's products ride on a member's Page would reverse that decision, so it is left for the owner to ask for.
- **Numbers on the muse's card** stay "videos the member made" (`videos.created_by_id`): a Page's older videos are the
  previous owner's.
- **History**: every change of owner is an `edit_logs` entry of kind `fanpage` (who, when, `{owner: {old, new}}`),
  readable through `/api/edit-logs?entity_type=fanpage&entity_id=<page>`. No screen shows it yet.

## Not done

- A queued video made by the director keeps waiting on a muse's Page when its products fit no more: a person swaps the
  product.
- No screen for the Page's owner history, and no way for a member to hand a Page to another member directly.
