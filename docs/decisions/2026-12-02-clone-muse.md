# 2026-12-02 — A competitor's video can be built by Muse

Asked for by the owner (2026-12-02). Extends [the draft decision](2026-12-01-clone-draft-and-title.md) and
[MP4 uploads](2026-11-26-upload-mp4.md).

- **Two ways, chosen in "Clone video":** "Dựng trong tool" (as before: scenes, then "Tạo video") or "Dựng bằng Muse",
  which keeps only the topic group, Whisper's result and a prompt. **No video is made until Muse uploads one**, so there
  are no empty drafts and no scene video is turned into an upload.
- **A group remembers its way** by its latest saved draft; no setting of its own, and no guessing by language. A group
  never saved starts on "Dựng trong tool".
- **The queue is the drafts built by Muse with no video of ours** (nor a hand mark). A member's Claude writes the prompt
  from Whisper's result (`competitor_muse_prompt_save`), Muse reads the queue (`competitor_muse_queue`) and uploads with
  `upload_finished_video` plus the competitor's and video's ids, which sets the source: the video says "Đã clone" and
  leaves the queue. The review gate is unchanged: nothing is posted unapproved.
- **The timed lines are a sentence (or a spoken list item) each, from its first word to its last, to a tenth of a
  second** (`--word_timestamps`), so silence is not counted in.
- **Whisper's result can be corrected** in the dialog and is saved with "Lưu"; a video cloned in the app carries it
  (`competitor_source.transcript`).
