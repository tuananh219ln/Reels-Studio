# The Săn Sale cover: product name, bigger price and discount, bigger small parts

Date: 2026-12-11. Changes one line of [the designed cover](2026-12-10-sansale-cover-still.md).

**Decision.** On the cover the big gradient line shows the product's short name (`shortName`, upper case, font size shrunk to
fit) instead of `hook[2]`. The first hook line (the category, e.g. "VGA") stays above it. An episode without a short name falls
back to `hook[2]` as before. The video's hook scenes are not touched.

**Also.** The deal price is bigger (138 px) in a box of its own; the discount is a pink badge (110 px) on the photo's top-right corner
with the old price struck through inside it. Small parts (CPU, RAM, SSD, cooler, PSU) get a 840 px photo frame instead of 700 px,
because they look small in the square; case, GPU and mainboard keep 700 px.

**Why.** `hook[2]` was usually the price ("2990K"), which the deal-price box and the discount already show below it; a member
asked for the name there instead.

**Not done.** A person has not yet watched a sample cover (needed for a template change, see AGENTS.md).
