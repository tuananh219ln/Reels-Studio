# 2026-11-29 — "Tự viết": "Đọc:" and "Tìm:" per scene, "Import .txt", and no scene dropped

From the owner's spec "Tự viết hỗ trợ Đọc/Tìm và Import .txt" (2026-11-29). Extends
[2026-11-03 "Tự viết"](../decisions.md) (the plain-text format stays; scripts without the new lines are read as
before) and narrows [the outro switch](2026-11-19-group-outro-cta.md) for hand-written videos.

- **One format, one parser.** Blank-line blocks, `Đọc:` narration, `Tìm:` keywords, the rest on-screen text
  ([content.md](../content.md#self-written-scripts)). The topic box is the title scene's block.
  `script_text.py` reads it for the web (which previews through the api), the file import and MCP.
- **At most 12 content scenes** (was 20), refused, never cut. "Nhân bản" of a competitor's video fits its script
  into 12 by joining neighbouring scenes, as it did into 20.
- **The outro no longer drops a member's last dish.** It deleted the last scene whenever its words asked to
  follow, share or save, and the spec's format joins that call to the last dish's narration, so the dish was lost
  without a word. In a hand-written video it now replaces only a scene in which every line and sentence asks.
  AI-written videos keep the earlier rule.
- **"Chia cảnh từ lời đọc" is optional and off by default** (the spec: with MCP, the member's own assistant does
  it at no cost to the team). It is a job (`script_split`) of the topic group, one per member at a time, with
  its input and answer in `jobs.params`; no table. It never creates a video. Code, not only the AI, lists the
  banned words, the healing claims and every change to the narration.
- **MCP extends the existing tools** (`create_video_from_script`, `update_scene`) instead of adding two with the
  spec's names, which were examples.
- **`videos.source_note`** (migration 0144) keeps the file's name or the source link.
