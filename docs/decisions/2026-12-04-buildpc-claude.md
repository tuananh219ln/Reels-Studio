# 2026-12-04 — Claude writes the narration of a Build PC episode

From the series handbook ("Sổ tay series săn sale build PC", sections 3, 4 and 8): the narration follows eight beats, in the
voice of a PC enthusiast telling friends about a hunt, with prices said in "củ" and one honest drawback. The team does not
want to write it by hand ("phải dùng Claude viết kịch bản như video gốc").

This **reverses one line of [2026-12-03-buildpc-video.md](2026-12-03-buildpc-video.md)** ("no Claude call and no job"), by
the user's request: an episode may now ask for one narration call. Everything else of that decision stands: the scenes, their
texts and their timing still come from the episode data, never from the AI.

## Decision

- **A switch on "Tạo tập Build PC", "Để Claude viết lời đọc"** (`ai_script` on `POST /api/videos`, on by default). On: the
  scenes are made from the template as before (so the episode is complete at once) and a normal **"script" job** is queued
  for the video. Off: nothing changes, the template's narration stays and no AI is used.
- **The job** (`jobs.write_buildpc_voices`, picked by `run_script_job` for a video with `videos.buildpc`) asks the LLM
  once, once more when the answer is unusable (as every script does), and replaces **only** the narration of the episode's
  own scenes, the caption, the hashtags and the title options. Scene texts, photos, timing and motion are untouched.
  `buildpc.written` marks it done, so a retried job spends no second call. When the call fails the job fails with the reason
  and the template's narration stays: the episode is never left without one. Reusing the "script" kind adds no job label.
  No photo search is queued after it (`_is_episode`): an episode's photos are its product's.
- **The prompt is app data, the format is code** (as in [docs/content.md](../content.md)). The handbook's words
  (roles, 8 beats, voice rules, caption format) are `prompts/buildpc_default.txt`; the facts of the episode, the list of scenes
  and their roles, and the JSON output (`voices` keyed by scene id, `caption`, `hashtags`, `titles`) are
  `buildpc_script.py`, so editing the words can never break the answer. The group's banned words are added.
- **Facts only.** The prompt gets the episode's own data: part, product, deal and reference prices each with its spoken form
  ("2.700.000đ, đọc: hai củ bảy", so the voice and the screen agree), saving, tags, features, "hợp với", the warning, and,
  from a configuration, the board (parts hunted, left, spent, budget, reference total), the configuration's name, platform
  and purpose. Three optional notes of the member (`reason`, `technical`, `drawback`, 300 characters each) give the AI the
  "why", the one technical point and the real downside; the AI is told to use nothing else and to drop a beat it has no fact
  for, never to write a placeholder or invent a number. The answer is refused (and asked again) when a scene has no
  narration, it is over 1000 characters, it keeps a "[...]" gap, or the whole is over 450 words.
- `episode_of` adds `context` (name, platform, purpose of the configuration) to the episode; `check_episode` keeps the
  notes and the context only when given.

## Not done

- The quality of the writing is not judged by tests: a person has to read a real episode's narration against the handbook and
  tune `buildpc_default.txt`. No real LLM call was made in this work (fake services only).
- The narration is not checked for the 230–290 words the handbook asks (only the upper bound); a scene's seconds still come from
  the voice ("Dựng cảnh" makes the narration first).
- Episodes made before this change keep the template's narration; there is no "write again" button yet.
