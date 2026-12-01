# 2026-12-01 — A competitor's video says it was already made

Asked for by the owner (2026-12-01): "mark which of a competitor's videos have been cloned". Extends
[the clone decision](2026-11-18-competitor-clone-video.md).

- **Recognised from what is saved, by Facebook's video id.** Our videos' `competitor_source_url` ("Clone video"), and
  `source_note` when it holds the video's Facebook link or a downloaded file's name with `[<id>]` (scripts made by a
  member's assistant, "Import .txt"). By id, so a new scan keeps knowing it. A short share link holds no id and is not
  recognised.
- **A hand mark for the rest** ("Đánh dấu đã làm", table `competitor_video_marks`, migration 0151): a script made
  without its link, or a video made outside the app. Any member marks and unmarks any of the team's competitors' videos.
- **The whole team sees both**, so two members do not make the same video. Cloning one again stays allowed: the dialog
  only says who made it.
- **A deleted video of ours takes its tag with it.** Nothing else is remembered about it.
