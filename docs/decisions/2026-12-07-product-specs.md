# PC part specs on a stock product (2026-12-07)

Compatibility warnings for the Build PC series need to know what a product is. Step 1 of four.

- `affiliate_products.specs` (JSONB, migration 0162) holds `part`, `socket`, `ram_type`, `board_size`, `case_boards`,
  `psu_watt`, `ram_sticks`, `variants_ambiguous` and, later, measured numbers, each with `source[field]`: `name`,
  `manual` or `mcp`.
- Read from the name by `product_specs.py` on every new or renamed product (a model event, so the form, files, the
  sheet and Shopee all go through it) and once for the whole stock by the migration. Only `name` fields are replaced.
- Nothing is guessed: a name that says nothing, or two different things, leaves the field empty. Anything that is no
  PC part has `{}`.
- What a thing is comes from the first noun in the name ("Tản nhiệt CPU" is a cooler); a chipset counts as one for a
  main board, since many board names say no other.
- `variants_ambiguous` looks for two models, watt figures or sizes, not for a "|" alone: shops use "|" between
  marketing words too.
- No outside part database or API is called.

## Writing them (step 3)

- Any member writes a part's specs, not only whoever added the product: they are facts about the part, and change
  neither the price, the link nor the approval.
- A field an assistant writes is `mcp`; a measured figure (mm, W) is refused without `source_url`.
- Clearing a field gives it back to the name.
