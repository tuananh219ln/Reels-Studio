# 2026-12-07 — A Sansale video's sound ends at −14 LUFS and under −1 dBTP; the page shows its real length

Found by the owner on video 887 (the first with Tính năng scenes, [decision](2026-12-06-sansale-features.md)): the QC failed
"Đỉnh tiếng" at 0.0 dBTP (the QC wants −1 or lower), and the page still said "15 giây".

## Decision

- **The peak was not the new scenes' sound effects alone.** `postfx.sh` normalised to −13 LUFS with a −1.5 dBTP cap and encoded AAC
  on top; that encode adds 1–3 dB to a peak, and the beat and the effects pile up. Measured on CI's own MP4s: `Mau01` −0.8,
  `Review-AulaAU75` −0.2, `Features-TufB760M` 0.0 and `Features-ShopPhoto` +0.5 dBTP, so the 15 s videos were near the edge too.
  A bare limiter did not help: it flattens the tops and the AAC encode overshoots them even more.
- **The fix is in the finish, not in the template's sound mix**: a gentle compressor (`acompressor`, threshold 0.1, ratio 4)
  before `loudnorm=I=-14:TP=-3`. On the raw sound of `Features-ShopPhoto` that gives −14.7 LUFS and −2.8 dBTP after the AAC
  encode (before: −15.6 LUFS and +1.3), on a mix of the template's own sounds −14.8 LUFS and −2.3 dBTP. The target is −14, the
  QC's own. The sounds and the beat keep their levels; only the loudest tops are pressed. `test_sansale_postfx.py` mixes the
  template's own sounds as the template stacks them, runs `postfx.sh` and asks `qc.check_audio` for a pass on both checks.
- **A person listens to a render after this change** (AGENTS.md): the compressor changes how the booms and the beat sound.
- **The page's length is the api's**: `sansale.seconds(episode)` (450 frames plus the scenes after the price, at 30 per second)
  goes out as `sansale.seconds`, and the header and the "Lời đọc" note show it ("28,4 giây"). The MP4 runs a tenth longer.
