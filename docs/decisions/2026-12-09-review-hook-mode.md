# A Review's hook accent line can say the percent or the money saved

Date: 2026-12-09

**Decision.** `hook_mode` ("percent" or "money") and the price-follow of `sansale_price.follow` now apply to the
`sansale-review` kind as well as Build PC: the accent line (third hook line) is made again from the two prices when the
member picks a kind or changes a price, unless the member typed the line in the same request. The Review editor shows the
same "Dòng nhấn nói về" switch.

**Why.** The spec asks for it; a review's hook has the same three-line shape, so the Build PC code is reused as is.

## Footage hint by category

The Features block of a Review shows a one-line, non-blocking list of footage worth shooting when the product's name
matches a known category (first: mechanical keyboard). It only reminds; locking the render on footage is deferred, as the
spec says. Lists live in `web/src/lib/footageChecklist.ts`.
