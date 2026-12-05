# 2026-12-04 — The progress and the wrap-up are drawn from the configuration

From the series handbook ("Sổ tay series săn sale build PC", sections 3 and 5): the progress shows the board of parts that
unlock, the money spent against the budget and what is left, and the last episode sums the whole PC up. Until now the progress
scene showed only this episode's own price as "TỔNG GIÁ DEAL ĐÃ TÌM" and counted `done` by hand.

## Decision

- **An episode made from a part carries the board** (`buildpc_config.episode_of`): `series.items` (each part, in the
  configuration's order, with its deal price once its episode exists; this episode's own is the price typed on the form),
  `series.budget`, and, for the last part, `series.reference_total` (the reference prices of the eight parts, only when
  all eight are set). `series.spent` is **summed from the cells** in `buildpc.check_episode` (`_board`), never typed.
  An episode with no `items` (a standalone one, or a series typed by hand) keeps the old scenes.
- **Progress scene**: a 2×4 board of cells, green with the price once hunted, "CHƯA SĂN" before (the one of this episode
  in the accent colour), a bar of the money spent against the budget, "ĐÃ CHI", "CÒN LẠI …" (or "VƯỢT NGÂN SÁCH …"), then
  "TẬP NN SĂN GÌ?" with the next parts. Its narration says what was spent and what is left.
- **The "parts" scene** takes the configuration's own part names and lights this episode's by its place, not by comparing
  names (the board says "VGA" and "NGUỒN", the old list "GPU" and "PSU").
- **Wrap-up scene (`wrapup`)** replaces "progress" in the last part of a series with a board (`buildpc.is_finale`): every
  part with its deal price, "TỔNG GIÁ SĂN ĐƯỢC", "MUA LẺ THƯỜNG …" and "TIẾT KIỆM …" when the reference total is known and
  higher, then "MÙA SAU BUILD GÌ?". Its narration asks the handbook's closing question. No saving is claimed without a
  reference total.
- A part's deal price is read from the video of its episode when that is made; a part with no episode yet counts nothing.
  Deleting an episode's video takes its price off the board of the episodes made after.

## Not done

- A person has to watch a rendered progress and wrap-up against [ux-guidelines](../ux-guidelines.md): the layout (2×4
  board, 8 rows, bottom at about y 1450) is placed by numbers, inside the safe area, not yet seen.
- The episodes made before this change keep their typed series.
- "Tổng giá nếu mua lẻ" counts the typed reference prices of the parts, as the handbook asks to record from episode 1;
  nothing keeps a dated screenshot.
