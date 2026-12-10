# 2026-12-08 — "Hợp với ai" is called "Dành cho"

Asked by the owner: "Hợp với ai" read badly in Build PC and Review; "Dành cho" reads better.

- **Renamed where a member or the video shows it:** the scene's name and its switch on the video page, the "Dành cho" box of
  Đánh giá nhanh (Review), the word drawn in the Review video (`HỢP VỚI` → `DÀNH CHO`), the in-app guides, the api's error text,
  the MCP tool descriptions and the voice scene label.
- **Not renamed:** the data field `fit` / `fit_for`, code comments, older decisions (history), and the older Build PC
  script's spoken line "Hợp với …" (`buildpc.py`), which is a sentence, not a label.
- **A person must watch a Review sample MP4** (the render's drawn word changed) and say so in the PR.
- **Checks:** web typecheck and lint; the api test and the e2e test that name the old label were updated to the new one.
