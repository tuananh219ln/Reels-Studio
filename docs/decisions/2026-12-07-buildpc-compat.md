# Build PC compatibility warnings (2026-12-07)

Step 2 of four, over [the product specs](2026-12-07-product-specs.md). A configuration with a DDR4 board offered DDR5
memory with nothing said.

- **The rules warn, they never block.** `ok | warn | unknown`; a side that does not say is `unknown`, never `ok`.
  "Tạo tập" with a warning asks ("Vẫn tạo" / "Chọn món khác").
- Rules: `socket`, `ram_type`, `cooler_socket` (the processor's socket, the board's when there is none yet), `budget`
  (stock price over the part's planned share), `bios` (Ryzen 9000 on a 600-series board, Intel 14th gen on a 600-series
  one) and `variant`.
- A product is checked against **every other part that has a product**, whether or not its episode is made, in either
  order of choosing. A part chosen is part of the build; "Đã chi" still counts made episodes only.
- A link selling several variants (`variants_ambiguous`) needs `buildpc_slots.variant` (migration 0163) before its
  episode: the one thing that locks, since neither the rules nor the price can be read without it. The variant is read
  like a name, and is the video's display name unless the member words another.
- The API sits with the configurations: `GET /api/buildpc-configs/{id}/compat` and `…/slots/{position}/candidates`.
