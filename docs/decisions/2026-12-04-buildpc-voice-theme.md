# 2026-12-04 — Build PC: prices said with "củ", and an orange theme by default

From the series handbook ("Sổ tay series săn sale build PC", sections 4 and 5).

## Decision

- **The voice says a million as "củ"** (`buildpc.spoken_price`): 2,700,000 is "hai củ bảy", 3,000,000 "ba củ", 12,000,000
  "12 củ", an odd 3,450,000 "ba củ 450 nghìn"; below a million still "700 nghìn" (the handbook's "cành" is slang a voice may
  misread). The **screen keeps the exact number** (`money`): the "refprice" caption is now "GIÁ THAM KHẢO 3.400.000Đ –
  3.700.000Đ", where it used the spoken words, so the voice and the screen say the same price in two ways and never a
  different one (the rival series said 590K, 600K+ and "hơn 600 cành" for one price).
- **`orange-hud` is the default theme** (`buildpc.DEFAULT_THEME`): `red-hud` with an orange accent and a yellow brand. The handbook
  says not to reuse the rival series' black, red and green. `red-hud` stays and an episode that names it keeps it;
  episodes already stored with `red-hud` are unchanged.

## Not done

- A person has to watch a rendered episode in orange against [ux-guidelines](../ux-guidelines.md): the contrast of the
  orange on black and the green price are only checked in numbers here.
- The theme is not a choice on the form yet.
