# 2026-11-28 — A scene's warnings in one box, grouped by field

Asked by Nam dev: a scene could stack six yellow boxes (word count, each banned word in the text, each again in the
narration, a long title line), each with its own button, and the voice key's problem repeated under every scene.

- **Red reasons stay as they were**, one line each and always shown: they stop the render.
- **Yellow warnings go in one box per scene** ([SceneWarnings](../web/src/components/video/SceneWarnings.tsx)):
  "N cảnh báo", then one group per field with **one** fix button (the first of its warnings the card can fix in one
  step). From three warnings the box starts folded to "N cảnh báo ở <fields>"; fewer start open. The fold is the
  page's own state, not saved.
- **Banned words are listed together**: the api's `issues` now carry the banned word itself (`word`) beside the
  message, so the page lists a field's banned words on one line without reading the message text. `blocking`,
  `warnings` and the MCP tools are unchanged.
- **This narrows [the scene warning fixes](2026-11-14-scene-warning-fixes.md)**: a banned word had no button there.
  Its group now has the field's button ("Sửa chữ", "Sửa lời đọc"), which only puts the cursor in the field; what to
  write is still the member's call.
- **The voice services' problems show once per video** (`VoiceProblems`, at the top of the scenes) instead of under
  every scene's voice picker; the pickers of "Thiết lập", the preview and the topic groups still show them.

The other screens with stacked warnings (video top, post content, review card, articles, MP4 upload, shuffle, title
motion, the 30-day plan, comment sets) follow in a separate PR.
