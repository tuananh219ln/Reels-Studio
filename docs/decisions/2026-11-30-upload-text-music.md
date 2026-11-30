# 2026-11-30 — A finished MP4 takes words and music; affiliate videos are not drafted from scenes

Asked by a member: Muse makes the affiliate videos, silent, and pushes them onto the right product; editing a drafted
scene video took too long. The page of such a video should only "add text, add music".

**Changes** [2026-11-26-upload-mp4](2026-11-26-upload-mp4.md) (the file was posted as it is, never rendered) and
**reverses** [2026-11-30-product-video-draft](2026-11-30-product-video-draft.md) ("Tạo video nháp", removed).

## Decision

- An "MP4 tải lên" video may get **up to 10 texts** (top, middle or bottom, from and to a second) and **background
  music** (library or upload, volume, start second).
- **"Xuất video"** (a render job on the server, never a render machine) makes the MP4 from the sent file. Without text the
  picture is copied untouched; the video's own sound is kept and the music mixed under it. Removing everything goes back
  to the sent file, byte for byte. The sent file is always kept.
- **The review gate holds for the exported file**: an unexported change blocks "Duyệt" and posting, and an export sends
  the video back to review, as a render does. **An export never auto-approves.**
- "Thay MP4" keeps the texts and music, to be exported over the new file.
- **No draft button for product videos.** The assistant uploads the MP4 and attaches the product with the existing MCP
  tools; the copied request now asks for exactly that.
- No new table or column: the texts live in `videos.source_mp4`, the music in the columns every video has.

## Added the same day

Asked after the first use: preview and the title scene's features, texts that leave by themselves, settings on the page.

- The texts are drawn in the **video's title look** (box style, colours, size, case, font, safe edges), set in "Thiết lập
  chữ" beside the player; this replaces the three fixed styles.
- The page previews the sent file with the exact boxes over it, and a box can be dragged.
- A new text leaves after 3 seconds ("Tắt sau"), empty to stay.

## Not done

- No per-text style, title motion or PC Shopee title styles; the preview plays no music; no MCP tool for texts.
- No ducking: the music's volume is the only balance with the video's own sound.
- Videos already drafted by "Tạo video nháp" stay as ordinary videos.
