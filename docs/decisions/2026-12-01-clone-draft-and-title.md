# 2026-12-01 — Whisper's title is the video's caption, and the dialog's text can be saved

Asked for by the owner (2026-12-01). Extends [Whisper in "Clone video"](2026-12-01-clone-whisper.md).

- **The title is the caption's first sentence as Whisper's download reads it** (the competitor's own words, not the
  translation Facebook may show the scan account), so every spoken sentence becomes a scene. Without a caption, or when
  the caption opens with the first spoken sentence, that sentence is the title as before. A program installed before
  this change sends no caption; run the installer again.
- **"Lưu nháp"** keeps the dialog's title and script on the server (table `competitor_clone_drafts`, migration 0152),
  and what Whisper writes is saved by itself. One draft per competitor video for the whole team, the last save winning;
  opening the dialog again shows it, with a way back to the caption's version. Making the video keeps the draft.
- **The whole result is kept with it**, laid out as the team's own Whisper tool writes it (link, title, channel,
  length, views, language, caption, words, timed words), shown in the dialog as "Bản Whisper" to copy or download. The
  script box keeps the app's scene format, which "Tạo video" needs.
- **A member's assistant reads it** (`competitor_video_details` returns `draft`), so the transcript need not be sent to
  it as a file.
