# 2026-12-04 — A "Cấu hình" holds the eight parts of one Build PC series

Asked by the owner: the products of the series are chosen from the Shopee stock and go by configuration ("Cấu hình 1"
only offers its own eight products), one product a day in order. The series handbook ("Sổ tay series săn sale build PC",
section 6) is the plan the code follows.

## Decision

- **A configuration is one PC of eight parts** (`buildpc_configs`, `buildpc_slots`, migration 0160): name, platform
  ("AMD AM5 · DDR5"), main purpose, budget and the group whose stock it is chosen from. Each part (`buildpc_slots`)
  holds the product, the reference price and the episode made from it.
- **Order and shares are the handbook's** (`buildpc_config.PARTS`): Mainboard 10%, CPU 16%, RAM 11%, SSD 7%, Case 4%,
  VGA 38%, Nguồn 6%, Tản nhiệt 4%, and 4% kept as a reserve no part holds. The planned amount of a part is its share of the
  budget rounded to 10,000đ and is planned again when the budget changes.
- **One part, one product, one episode a day.** A part takes an approved Shopee product of the configuration's group that
  is in no other part of it (404 `product_not_found`, 409 `product_other_group`, `product_not_approved`,
  `product_in_config`). The reference price is typed: the stock holds one price.
- **An episode is made from a part**: `POST /api/videos` takes `slot_id` for a "buildpc" video. The part decides the
  episode's number, the part's name, the series (`total` 8, `done` the parts before it, the next three parts), the group and
  the product, whatever the form sent. A part with no product is 409 `slot_without_product`; a part whose video still exists
  is 409 `slot_has_episode` (delete the video to make it again). The part keeps the video (`video_id`, set null when the
  video is deleted).
- **Who**: every member sees every configuration; only the member who made one changes or deletes it
  (403 `not_config_owner`). `/buildpc` is in the menu under "Tạo nội dung", with a guide (`guides/buildpc.md`).
- Standalone episodes (the "Tạo tập Build PC" form without a configuration) stay.

## Not done

- Spent and remaining budget, the 8-cell board with locked and unlocked parts, and the season wrap-up episode
  (handbook sections 3 and 5) are not drawn from the configuration yet: the "progress" scene still shows the typed series.
- Claude writing the narration from the product and the configuration (handbook sections 4 and 8).
- Reordering the parts, or a configuration with other than eight parts.
