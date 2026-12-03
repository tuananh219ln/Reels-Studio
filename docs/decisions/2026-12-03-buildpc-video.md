# 2026-12-03 — "Săn Sale Build PC": a third video style made of ten "Cảnh động"

Asked by Looper (issue #460, spec "Template video Săn Sale Build PC"). A vertical motion-graphics video of about 41
seconds, ten fixed scenes, made as a series. Each episode only needs its data (products, prices, features, photos).

## Decision

- **HyperFrames draws the scenes, not a hand-written Playwright capture.** HyperFrames, GSAP and headless Chrome are
  already in `api/Dockerfile.worker`. The spec's `capture.js`, `render.sh` and its 4 parallel workers are dropped.
- **Remotion is not used**: it was ruled out in [decisions.md](../decisions.md) (2026-10-31, 11-07, 11-23) because its
  licence is paid for a team above three people.
- **Each of the ten scenes is a "Cảnh động"** (`motion.py`). FFmpeg still joins the scenes and mixes voice and music;
  HyperFrames never renders the whole video. The render core does not change and there is no new job type.
- **The markup is written by code, as `title_motion.py` does** (`buildpc.py`): the same untrusted-markup check
  (`motion.check_markup`), the photo shown as `assets/photo.jpg`, the sounds through `SceneSound`.
- **Looks live in a theme file** (`buildpc_themes/<name>.json`, default `red-hud`), with `extends` so a second theme is a
  few lines. Scene code reads the theme; it never holds a colour.
- **An entrance keeps its speed whatever the narration's length**: only the hold stretches to `seconds`. A scene that is
  too short for its features is refused with what to change, not squeezed.
- **Dropped from the spec**: `cues.py`, Whisper ("mode B") and a separate `loudnorm`/`amix` script. The app's
  per-scene narration and `seconds_auto` replace the cues; its mix replaces the script.
- **An episode may stand alone or belong to a series, depending on the content** (the owner, 2026-12-03). So the series
  fields (the "0/8" progress bar, "TẬP 02 SĂN GÌ?") are optional per episode; an episode without them has neither scene
  10's progress part nor its teaser. Nothing is stored between episodes in phase 1.

## Phase 0 result (2026-12-03, a person still has to watch the MP4)

Scenes 7 (`deal`) and 8 (`features`) were built by hand with HyperFrames 0.9.19 + GSAP 3.15 on a Windows machine, no GPU,
one worker: the counting price with glow and chips, zoom and pan on a photo, `clip-path` polygon highlights with
`mix-blend-mode: screen`, and a self-drawing leader line all render correctly, in Vietnamese, at 1080×1920 and 30 fps.
8 seconds of video took 16.7 seconds to render, far inside a job's 10 minutes. Playwright is therefore not needed.

## Wiring (second PR)

- An episode is stored on the video: `videos.buildpc` (JSONB, migration 0159), checked by `buildpc.check_episode`;
  null for every other video.
- `buildpc` is in `videos.MODES` but **chosen per video** (`POST /api/videos` with `video_mode: "buildpc"` and `episode`),
  never by a group's "Kiểu video" (`GROUP_VIDEO_MODES` leaves it out) and never switched to or from (409). MCP and the
  competitor clone only accept "slides" and "single", so they cannot make one.
- `start_video` branches in one place: no Claude call and no job; the scenes and their narration are filled from the
  episode (`buildpc.scene_plan`) and members edit them. A standalone episode has 8 scenes; the series-only scenes
  ("parts", "progress") appear only when the episode has a `series`.

## The ten scenes (third PR)

- `buildpc_scenes.py`: one function per scene (`intro`, `question`, `parts`, `title`, `product`, `refprice`, `deal`,
  `features`, `fitfor`, `progress`) and `build(scene_id, episode, seconds)` as the one door. Same rules as scenes 7 and 8:
  theme colours only, entrance at the theme's speed, the hold follows the narration, no clock and no random numbers.
- The product photo (scenes `product`, `features`, `fitfor`) is `assets/photo.jpg`; `NEEDS_PHOTO` lists them.
- **The template's sounds are FFmpeg's own presets** (`whoosh`, `pop`, `click`, `rise`, `ding`, `success`, `swoosh`),
  placed at the second each motion lands (`sfx`), so there is nothing to license; the spec's sound files are not used.
- The 41-second sample's easing and rhythm are not copied frame by frame; a person compares a rendered episode with it.

## Making the scenes (fourth PR)

- **No new job kind.** A video has one active job, so "Dựng cảnh" (`POST /api/buildpc/{id}/build`) chains the existing
  jobs: the narration ("voice") when some is missing, then one "motion" job per scene. Each is queued when the one before
  has finished well (`buildpc_jobs.after_job`, called by the worker and by a render machine's `done`).
- **Narration first**: a scene's `seconds` follow its narration ("Tự khớp lời đọc"), and the scene's markup is written
  for those seconds. The chain starts only when a member presses "Dựng cảnh", never when the video is made, so no TTS
  credit is spent before the member has set the photos the scenes show.
- The chain's state is `videos.buildpc["build"]` (`todo`, and `error` when a scene could not be made, with the reason):
  a failure stops the chain; "Dựng cảnh" starts again from the first scene. No state is kept outside the column.
- The template's sounds are put on each scene when its motion has finished (`SceneSound.origin = "auto_buildpc"`, owned
  by `sync_sfx`; a member's own sounds stay).
- The product photo is each scene's own photo (`product`, `features`, `fitfor`): the member sets it on those scenes
  before "Dựng cảnh". An episode-level product photo is not built yet.

## Not done yet

- The form for an episode, the "Dựng cảnh" button and the guide in the app (the next PR).
- The multi-photo atlas and the SemiBold font. A scene whose photo is missing renders with an empty photo box.
- Whether the render is as smooth as the sample video, whether two renders of the same input are identical, and the
  audio level (-14 LUFS): all need a person or the real pipeline.
- Open questions for the owner: the logo file, licensed music, the channel's exact font. The font can be changed later
  without touching the scene code.
