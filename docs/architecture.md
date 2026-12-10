# Architecture

Status: built are the render core (see [Render Core](#render-core)), the web app with login and
user management (see [Web App and Auth](#web-app-and-auth)), and the video pipeline: topic →
Claude script → stored scene photos → server render, with the job queue and the worker service
(see [Video Pipeline](#video-pipeline)), with scene narration by ElevenLabs, the team music
library, prompts per topic group on `/knowledge`, posting to connected Facebook Pages (now or
scheduled) with the view-only post list and calendar, the Affiliate product list (Shopee and TikTok Shop,
with Shopee's API searching and making each Page's links), and TikTok versions posted by hand.
The full Knowledge Base (documents, food bank) is agreed design and not yet built.

## Tech Stack

**Frontend:** Next.js (React, TypeScript). The UI needs a scene editor, image assignment, a job
log, and a post calendar. A Streamlit UI cannot support these for multiple users.

**Backend:** Python with a FastAPI API and a separate worker for long-running jobs.

**Database:** PostgreSQL for users, sessions, videos, scenes, jobs, and editable settings; Knowledge
Base tables are planned.

**Queue:** the `jobs` table in Postgres, not Redis: at 1–3 videos a day a separate queue service is
not worth running. Long-running work never runs in the API process: renders and Claude script
generation run in the worker (Knowledge Base drafting will too).

**Rendering:** Python builds an FFmpeg filter graph:

- `zoompan` creates the Ken Burns motion.
- `overlay` places the text, followed by transitions and the audio mix.
- Pillow pre-renders text boxes as transparent PNGs.

**Rationale:**

- **Reference pipeline:** the pipeline stages follow
  [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) (MIT).
- **Own repository, not a fork:** MoneyPrinterTurbo carries many unused providers, OAuth flows,
  and a Streamlit UI. It also has no auth, no database, no scene model, and uses stock video clips
  instead of photos.
- **No MoviePy compositing:** MoviePy composites frames in Python and is the speed bottleneck. A
  native FFmpeg filter graph is faster, and porting the backend to Go would add no further speed.
- **Remotion:** allowed since 2026-12-04 ([decision](decisions/2026-12-04-remotion.md)) while 3 or fewer people use the tool (paid Company License from 4); present in `remotion/`; the worker renders "Săn Sale" videos with it ([decision](decisions/2026-12-05-sansale-render-worker.md)).

## Components

In development `docker-compose.yml` runs only `postgres`; `web`, `api`, and the worker run
natively. In production `api`, the worker, and `postgres` run on Coolify and `web` on Cloudflare
Workers (see [deployment.md](deployment.md#production)).

| Component | Responsibility |
|---|---|
| `web` | Next.js UI. Calls the API only. |
| `api` | FastAPI app ([api/](../api/)). Auth, videos, scenes, photo and MP3 uploads, the music library, stock search and picker for scene photos (Pexels, Unsplash, Pixabay, Wikimedia Commons, Openverse), previews, file serving, `/knowledge` settings, the job log. Enqueues jobs. |
| worker | Same `reels_api` package, started as `python -m reels_api worker`. Runs jobs: script writing, cloning and learning from a sample video (Claude), AI photos for scenes that have none (Gemini), renders (ElevenLabs narration, then FFmpeg), narration alone for the preview ("Tạo giọng thật", reused by the next render), and posting to the Facebook Page and taking posts off it. Between jobs it reads the posts' numbers on Facebook ([metrics.py](../api/src/reels_api/metrics.py)), looks again at live Facebook and Instagram posts to find one deleted on the platform (`metrics.recheck_due`: every 6 hours at first, then daily, then weekly) and checks each connected Page's token ([fanpages.py](../api/src/reels_api/fanpages.py)). |
| `postgres` | Relational data and the job queue. |
| storage | One folder of uploaded photos, MP3s (music, narration, and library tracks under `music/`), thumbnails, and MP4s, shared by the api and the worker (`STORAGE_DIR`). |

For a newly published Facebook post, the publish job's confirmation that the reel or article is live counts as its first check.

The api and the worker are one Python package so models, migrations, and database configuration
exist once; `reels_render` stays a library that needs only Pillow. Both images also install
`reels_render`, because the api draws previews and checks scene text with the renderer's own code.
Files go through a small storage layer ([storage.py](../api/src/reels_api/storage.py));
only a folder backend exists, chosen so an S3/R2 backend can be added later without touching video,
scene, or job logic.

**Render pipeline:** every scene photo is chosen by a member while editing (uploaded, picked from the stock grid, or found by "Tìm ảnh") and stored, so the render uses exactly the photo the preview showed. A photo cropped in the editor ("Chỉnh khung") is cut to 9:16 in the browser and stored in place of the old one by `POST /scenes/{id}/image/crop`, which validates it like an upload but keeps the scene's `image_source`, so an AI photo stays `ai:<model>`; the render needs no crop settings. The
worker then:

1. Makes the narration each scene still lacks (see [Narration](#narration)), then checks the total
   length again, because narration lengthens scenes.
2. Copies the stored photos, narration MP3s, and the optional music MP3 into a work folder.
3. Renders the text overlay PNGs.
4. Composes everything in a single FFmpeg filter graph with the music and narration, producing a
   9:16 MP4.

Code adapted from MoneyPrinterTurbo modules (voice, material search) keeps its MIT
attribution.

### Render Core

Steps 2–3 of the render pipeline are the Python package `reels_render` in
[worker/](../worker/), with a thin CLI (`python -m reels_render script.json -o out.mp4
[--music …] [--music-volume …]`). The worker calls the same callable `render_video`, which raises
typed errors (subclasses of `RenderError`) whose Vietnamese messages go into the job log.

- **Script input:** a JSON file with a title scene and content scenes, each with `text` and
  `seconds`, plus optional `image`, `keywords`, and `voice` (a narration audio file). Image paths are relative to the JSON file.
  `keywords` is a list of Vietnamese search terms, most specific first. See
  [samples/xuong-khop.json](../samples/xuong-khop.json).
- **Missing image means stock search (CLI path).** A scene whose `image` is empty, absent, or
  points to a missing file (with a warning) gets a Pixabay photo, searched by its `keywords` or, for
  a content scene without them, by its first text line. The title scene is searched only when it
  has `keywords`. The choice is random among the first three unused results, so re-renders vary.
  Stock photos live in the render's temp folder and are never written to the JSON. No source or
  license info is stored, by the owner's decision. The server render never reaches this path: it
  passes stored photos and no keywords.
- **Nobody to ask means an error.** `render_video` never reads the keyboard. A scene still without
  an image raises `MissingImagesError`; key, network, and rate-limit problems raise
  `StockSearchError`. Only the CLI, in a terminal, asks the user to drag an image in, copies it
  next to the script, and writes its path into `image`.
- **The title scene has its own image and length.** It never borrows scene 1's image. In the
  database it is a scene row marked as the title scene, 3 seconds by default.
- **Empty text means no text box.** The filter graph still gets a box input, a transparent pixel,
  so every scene keeps one image and one box.
- **"Khung ảnh" (`image_fit`, [framing.py](../worker/src/reels_render/framing.py)):** a scene's `image_fit` is
  `cover` when absent (the photo goes to FFmpeg, which cover-crops it). `auto`, `whole` or `square` build the whole
  1080×1920 frame with Pillow before FFmpeg: a 9:16 photo already padded with its blur has its sharp band taken out,
  then the photo (cut square at `image_crop_offset` for `square`) is laid across the full width over its covered,
  blurred, darkened copy with a soft shadow, Lanczos plus unsharp mask when enlarged. The text box goes above the
  photo, or below it when its `text_position` is in the lower half; with no `text_position` it goes in the block
  above the photo. Every framed photo of the video starts on one line, below the tallest text box of the video's
  framed scenes (`reserve`, found by the render from its scenes and by the api in `videos.text_reserve`), the text
  centred in that block, and `auto` cuts a photo square up to 1.6 wide. A photo that fills the frame leaves its
  text where it always went (the scene's or the video's `text_position`, else the template's). FFmpeg gets two layers: the
  blurred copy (with the shadow) as the scene's photo and the photo alone (`FramedInput`), each with its own
  `zoompan`; the photo zooms inside its fixed box at half the video's zoom and the copy at a quarter, with the video's
  motion, and the colour preset grades both after the photo is laid on.
- **Validation runs before FFmpeg.** The output is written to a temp file next to the target and
  replaced only after a successful render.
- **FFmpeg safety:** every file is passed with `-i` and referenced by stream label, never written
  into the filter graph. FFmpeg is called with an argument list, not a shell.
- **FFmpeg compatibility:** use only filters and options available since FFmpeg 4.3. The worker
  image uses Debian's FFmpeg package (7.1 at the time of writing), and CI runs the render parity
  test inside that image. The other CI jobs use a static FFmpeg 7.1.1 build
  (`.github/actions/setup-ffmpeg`), cached between runs.
- **Audio bed:** without music the video still gets a silent track. Narration is one track as long
  as the video, built per scene from exact sample counts (narration delayed 0.2 s past the
  crossfade, padded with silence), and added to the bed with `amerge` + `pan` at full level.
- **Narration lengthens its scene:** a scene lasts at least 0.2 s + the narration + 0.4 s, rounded
  up to a tenth of a second (`timeline.fit_seconds`); its `seconds` are the minimum. A scene whose seconds follow
  its narration ("Tự khớp lời đọc") is given 0.2 s + the narration + the video's "Nghỉ sau lời đọc"
  (`options.voice_pause`: 0.4, 0.7 or 1 s; 0.4 by default, as before) by the api, so the render itself is unchanged.
- **Letter case ("Dạng chữ", `RenderOptions.text_case` and `title_text_case`):** a script's text is read as typed
  (`markup.parse_scene_text(text, case="keep")`); the render draws each scene's lines in the case chosen for it
  (`render.scene_lines`): `"upper"`, every letter a capital as the original template (the default, and every video
  made before the option), or `"keep"`, as typed. Text layers take the scenes' case. The api draws its previews,
  checks that text fits, and draws layer pictures in the same case. A video that keeps the text as typed is sent to a
  render machine with that option, so a machine on older code refuses it instead of drawing capitals.
- **Backdrop ("Video xuyên suốt", `RenderOptions.backdrop`):** the title scene's photo or clip runs under every
  scene (`render.with_backdrop`); the content scenes bring no picture. The scenes join by hard cuts (`concat`)
  whatever their transitions, and scene colours are not used. A clip used from past its first second is first cut
  there (`render.trim_backdrop`), so it loops back to the title scene's start; it is then read again for each scene
  from where the scene before left it (`render.backdrop_start`: the scene's start × its speed, wrapped into the
  clip's length) with `-stream_loop -1`, so the joins are seamless and a short clip loops; a photo's motion runs once over
  the whole video (`zoompan` counts from the scene's first frame over the video's frames). Each text box is looped
  for its scene's seconds and fades in and out over 0.3 s (the title's only out, as it is the cover; the last
  scene's only in). Photo layers ("Ảnh món") are laid on only in this mode. The backdrop is always silent: no scene's "Tiếng gốc" (`video_sound`) or clip words are
  used over it. Off, the filter graph is the one it
  always was.
- **Font:** Be Vietnam Pro Black (OFL) is bundled in the package, not installed per machine.

### Render Machines

With "Render và cảnh động chạy trên máy render" on (`app_settings.render_on_node`), the worker runs every light step
of a `render` or `motion` job, then packs what the render needs ([render_nodes.py](../api/src/reels_api/render_nodes.py)):
a zip of the job's files and a `manifest.json` (the render script, music, options, the fingerprint to save, or the
motion markup) in storage under `jobs/<id>/`, and sets `jobs.node_stage = "ready"` (migration 0052). The job stays
`running`, so the video stays locked; the worker's restart recovery and its exit check skip jobs with a `node_stage`.
A render machine (`render_nodes` row, token stored hashed) claims the oldest ready job (`taken`, `node_id`,
`node_seen_at`), downloads the bundle, renders it with `render_nodes.render_bundle` (the same `render_video`, and
`motion.render_clip`, and QC), uploads the MP4 and calls `done`; the api then saves it with `jobs.save_render` or
`motion.attach`, exactly as the worker does, and deletes the bundle. `fail` fails the job with the machine's reason.
A taken job silent for 10 minutes returns to `ready` on the next claim. A `ready` job can be cancelled from the video
page; nothing renders it on the VPS while the switch is on. Machine endpoints (`/api/node/...`) authenticate by
bearer token only and are exempt from the Origin check (main.py); member endpoints (`/api/render-nodes`) use the
login cookie.

### Google Ảnh Through the Chrome Extension

The team's Chrome extension ([extension/](../extension/README.md), Manifest V3, installed unpacked) takes photos
from Google Ảnh in the member's own browser, because Google gives a server's search no photos (decision
2026-11-08). Its content script on the app's pages bridges `window.postMessage` (`source: "reels-page"` from the page,
`"reels-extension"` back) to its background script; [googleExtension.ts](../web/src/lib/googleExtension.ts) is the
page's side. `find` opens `google.com/search?udm=2` for each keyword in a background tab, one at a time 1.5 s apart;
the content script on that tab reads each result's original address from the page (`google-results.js`, the
`["https://…", height, width]` entries, Google's own thumbnails and photos under 500 px left out) and the tab is
closed. A `/sorry/` page (CAPTCHA) stops the search and is brought to the front. The page then posts each candidate to
`POST /api/scenes/{id}/media-from-url` with `auto: true`: a stock photo site ([stock_sites.py](../api/src/reels_api/stock_sites.py))
is refused with `stock_photo` before any download, a clip with `not_a_photo`, and a stored photo gets `image_auto`
(no longer shown on the scene card since 2026-11-14) and its link as `image_source`. `target` names the scene the right-click menu "Gửi ảnh vào
Reels Studio" sends to; the photo comes back to that page as `send-image` and is fetched like a pasted link.

### Competitor Analysis Through the Chrome Extension

"Phân tích đối thủ" (`/competitors`, [competitors.py](../api/src/reels_api/competitors.py),
[decision](decisions/2026-11-17-competitor-analyzer.md)) reads a competitor's Facebook Reels grid in the member's own
Chrome. `parse_url` makes the pasted link canonical (`facebook.com/<name>`, its `/reels` and `/videos` tabs,
`profile.php?id=`, `people/<name>/<id>`; other query parts dropped) and gives the grid's address. A scan is queued by
the page (`POST /api/competitors/scans`) or by MCP (`competitor_scan_start`); one waiting or running scan per
competitor and kind. The member's open page, with extension 1.5.0 or newer holding a second Facebook account's cookies
(its options page, [scan-account.js](../extension/scan-account.js); never sent to the api) and allowed in
incognito, claims the next one
(`POST /api/competitors/scanner/claim`, once a minute, at once after queuing and at once after a scan ends; one
running scan per member, a queued header-only scan before queued video scans, and a running one silent for 3
minutes is claimed again) and posts `scan-reels` to the extension, which opens an incognito
window (a hidden tab would not load more as it scrolls), replaces that window's facebook.com cookies with the saved
account's, opens the grid, injects [facebook-reels.js](../extension/facebook-reels.js)
with [selectors.json](../extension/selectors.json) (then, with `scope.videos`, the Videos tab the same way,
M5), and sends back `scan-batch` (up to 50
`{fb_video_id, views_raw, position, type}`), `scan-tick` and `scan-grid-done`. The page saves each batch
(`POST /api/competitors/scans/{id}/videos`, upserted on `(scan_id, fb_video_id)`, views normalized by `parse_views`),
then asks `POST /api/competitors/scans/{id}/enrich-targets` for `targets` (`{fb_video_id, url, comments}`: the
`fetch_captions_top_n` most viewed, then each grid's newest, oldest and one every 50 places for their posting
date) and sends them back as `scan-details`; the extension opens each reel 4–8 s apart and sends `scan-detail` (caption, sound,
length, counts and posting time as written, and for the first `comment_ids` up to 30 comments' text and
likes), saved with
`POST /api/competitors/scans/{id}/details`, then `scan-done`. The page ends it (`/finish`: `done`, `partial` or `failed`, with the Page's name, read from the heading, else from the tab title). A checkpoint or login page ends it as
`partial` and its window is left in front. `GET /api/competitors/scans/{id}` and `competitor_stats` give the numbers
summed in code (with `frequency`, how often each grid was posted to between its dated samples, M5), with the
latest report the member's Claude saved (`competitor_report_save`); `GET /api/competitors/compare?ids=` puts
2–10 competitors side by side by their latest scan; "Xóa dữ liệu"
(`DELETE /api/competitors/{id}`) removes the competitor with its scans, videos, comments and reports.


Version 2 of the page ([decision](decisions/2026-11-18-competitors-ui-v2.md)): before the grid the extension reads the
Page's header (`reelsStudioReadMeta`, injected alone so it uses nothing outside itself: name (the first `h1` of the
main area, never one in Messenger's panel), followers, verified badge, avatar address: `og:image`, else the square picture of at least 40 px nearest the name, never one
in Facebook's top bar, which is the scan account's own) and its background shrinks the avatar to 128 px; the page sends them with `finish`, where `competitors.finish` keeps the name, followers, badge and
`save_avatar` (Pillow re-encodes it to JPEG under `competitors/<id>/`, served by `GET /api/competitors/<id>/avatar`).
`POST /api/competitors/<id>/refresh-meta` queues a `meta_only` scan (header only; never a competitor's latest scan for
numbers). `GET /api/competitors` adds `display_name` (`custom_name`, else the name read, else the handle, else
"Kênh …" and the id's tail), `handle`, `avatar_url`, `is_verified`, `median_views`, `video_count`, `reels_count` and
`videos_count`; `PATCH /api/competitors/<id>` sets `custom_name` (the scanning member only);
`GET /api/competitors/<id>/videos?page=&limit=&sort=&q=` pages the latest scan's videos and `videos.csv` exports them.
When a scan ends `done`, `competitors.apply_threshold` ([decision](decisions/2026-11-18-competitors-video-threshold.md)):
a channel with 10 or more videos of 100K+ (or its `video_threshold_mode`) keeps only those; the numbers over everything
read are first stored in `competitor_scans.stats_snapshot`, which `stats()` returns, with `scanned_count`,
`stored_count` and `threshold_applied`. The videos endpoint takes `min_views`. The rule's two numbers are the team's
setting `competitor_threshold` (Cài đặt › Phân tích đối thủ, `GET`/`PUT /api/competitors/settings`). A reel's page also
gives `og:image`: the background shrinks it, `add_details` keeps a 128 px JPEG (`thumb_key`, served at
`/api/competitors/<id>/thumbs/<video id>`) ([decision](decisions/2026-11-18-competitors-thumbs-settings.md)).

"Clone" ([decision](decisions/2026-11-18-competitor-clone-video.md)): a video of the latest scan with a caption becomes a
"Tự viết" draft. `clone.clone_script` (pure code, no AI) turns the caption into a title and a script (hook, one scene
per idea or list item, the closing call to action; hashtags, emoji and "Xem thêm" dropped; at most 20 scenes and 5000
characters; `thin` when the caption is only a title). `GET /api/competitors/<id>/videos/<fb_video_id>/clone-preview`
shows it with the sample comment count; `POST .../clone` (`knowledge_topic_id`, `video_mode`, edited `topic` and
`script`) calls `routes_videos.start_video` in `manual` mode, queues no job, allows 20 clones a minute per member, and
saves the source on the video (migration 0109): `competitor_source_url` (only a `https://www.facebook.com/` link),
`competitor_source_name` and `competitor_source_video_id` (`ON DELETE SET NULL`). Copies keep the three;
`GET /api/videos/<id>` returns `competitor_source` with the source's sample comments. `POST .../scan-comments` (the
scanning member only) queues a `meta_only` scan whose `scope` has `comments_for` (fb ids) and `source_scan_id`: the
page runs it with `maxVideos: 1` (the grid batch is ignored), `enrich-targets` returns only those videos with
comments, and `add_details` writes to the source scan's rows. Up to 20 videos join one waiting comments scan.

"Whisper" in that dialog ([decision](decisions/2026-12-01-clone-whisper.md)) takes the script from what the video says:
the page posts `whisper` with the video's link to the extension (1.9.0, feature `whisper`,
[whisperExtension.ts](../web/src/lib/whisperExtension.ts)), which opens a Native Messaging port to
`xyz.quangdang.reels_whisper` ([whisper_host.py](../api/scripts/whisper_host.py), run by the Python of a Whisper folder
on the member's computer; Facebook links only, at most 10 minutes, one at a time). It answers `{language, segments}` or
`{error}` and keeps no file. The page sends the segments to `POST .../clone-transcript`, where
`clone.transcript_script` (pure code) makes the first sentence the title and each sentence or spoken list item a scene
with the words unchanged, joining neighbours past 12 scenes and refusing what still does not fit; nothing is saved until
`POST .../clone`. The server never downloads the video.

The program also answers a `report` (the result as text, `whisper_host.report`), kept as the draft's `transcript`,
and the video's `caption` as posted; its first sentence is then the title and every spoken
sentence a scene. "Lưu nháp" (and each transcript, by itself) puts the dialog's title and script in
`competitor_clone_drafts` through `PUT .../draft` (migration 0152, one per competitor video, team-wide); `clone-preview`
and MCP's `competitor_video_details` return it as `draft`
([decision](decisions/2026-12-01-clone-draft-and-title.md)).

A draft also keeps the topic group, the way the video is built (`studio` or `muse`) and Muse's prompt (migration 0153,
[decision](decisions/2026-12-02-clone-muse.md)). The dialog starts a group on the way of its latest draft. A `muse` draft
with no video of ours is "Chờ Muse" in the list (`waiting`) and in MCP's `competitor_muse_queue`; Claude saves the prompt
with `competitor_muse_prompt_save`, and `upload_finished_video` with `competitor_id` and `fb_video_id` makes the MP4 video
with its source set, which takes it off the queue. A video made from a competitor's carries Whisper's result in
`competitor_source.transcript`.

Videos the team has made already ([decision](decisions/2026-12-01-competitor-done-marks.md),
[competitor_done.py](../api/src/reels_api/competitor_done.py)): each video of the list carries `done` — our videos whose
`competitor_source_url` or `source_note` holds its Facebook id (a link, or `[<id>]` in a file's name), newest five, and
the hand mark of `competitor_video_marks` (migration 0151, one per competitor and Facebook id). `PUT` / `DELETE
/api/competitors/<id>/videos/<fb_video_id>/mark` set and clear it (any member), `todo=true` lists only the others, and
MCP's `competitor_top_videos` and `competitor_video_details` return the same `done`.

### Automatic scene footage

`auto_footage.py` optionally runs inside the existing post-script `photos` job, before its photo search. Enable
"Tự tìm và chọn clip theo kịch bản" once on Cài đặt › AI và nguồn tư liệu (`PUT /api/settings/auto-footage`,
`{"enabled": true}`); this also enables the post-script job. `GET /api/settings/sources` returns `auto_footage`.
The switch is shared, logged, and off by default because selecting footage uses the active image-capable LLM.

The worker searches public YouTube videos using `youtube_footage.py` (bounded `yt-dlp` subprocesses), then Pexels
and Pixabay Videos in the group's configured source order. No manual links or additional search key are needed
for YouTube; stock sources still need their own keys. No TikTok/Facebook automatic search is implemented.
One unused candidate per source, at most three per scene, is downloaded. Two frames per candidate window, centre
cropped to the render's 9:16 frame, go to
the LLM, which chooses one of six windows or rejects the clip. Every attempt increments the job's LLM call count
before sending it. Invalid choices are rejected; provider failures stop further paid attempts in that job.

When footage selection can run, the job first makes the scenes' narration (the same voices a render reuses), so
selected footage is cut to the scene's real length (`fit_seconds` of the narration and pauses) plus 0.4 seconds for
transitions instead of the script's estimate; a clip the narration would outlast is no longer frozen on its last
frame. It is checked as an uploaded clip, stored silent, and marked `image_auto`, with its source in
`image_source`. Existing media is preserved. A single-backdrop video's title alone gets footage; its content scenes keep photos for insets.
No suitable clip means the existing photo search. YouTube blocking, missing models and absent stock keys do not
break the script. This is selection assistance, not a guarantee the image is correct; review remains required.
See [the decision](decisions/2026-11-13-automatic-scene-footage.md) for limits and failure behavior.

![The shared automatic footage switch](images/automatic-footage.png)

### Reworking unpublished videos

"Nâng cấp video chưa đăng" (`/videos/rework`, linked from the footage switch) lets the maker pick up to 50 of
their own videos and queue one `rework` job each (`POST /api/rework/videos` `{ids, replace_manual, render_after}`;
`GET /api/rework/videos` lists their latest 500 videos with why each is or is not eligible and its last rework).
The handler only checks and enqueues: the whole batch is refused (409) when any video was posted, is being posted,
is scheduled or deleted on a Page (`publications` pending/scheduled/published/deleted), has no script, keeps a
clip's own sound, or already has a job; a teammate's video is 403. Queued posting approvals
(`page_queue_items`) of the batch are withdrawn, so a reworked MP4 is never auto-posted on the old approval.

The worker ([rework.py](../api/src/reels_api/rework.py)) asks the active LLM once
([rework_default.txt](../api/src/reels_api/prompts/rework_default.txt), with the group's photo hint and banned
words as data) for each scene's new text, voice and keywords, same ids and order; any invalid scene rejects the
whole answer and nothing changes. Then it makes the narration and runs the footage search (preferring footage
whatever the shared switch says) for the automatic scenes and those without media, or for every scene when
`replace_manual` is set; a scene where nothing new is found keeps its old media. Finally it queues a render; it
never posts. Progress is checkpointed in the job's `edit_prompt` (`stage` script → voice → media → done,
`replaced`, `kept`) so a retry resumes without a second script call, and a retry refuses to run when the video was
edited after the failed attempt (a signature of the scenes' text, voice, keywords, timing and media).

### Media Library ("Kho tư liệu")

Photos and clips gathered once and used in any scene ([routes_media.py](../api/src/reels_api/routes_media.py)).

- **A dragged folder** is uploaded by the browser one file per request (`POST /api/media`, the file and its folder
  path), like every upload: a photo with the photo rules (jpg, png, webp, 15 MB), a clip with the clip rules (50 MB,
  MP4/MOV/WebM), a clip over a minute keeping its first minute. Folder paths are normalised (NFC, `/`, no empty or
  dot parts, 200 characters).
- **Pasted links** (`POST /api/media/links`, ten at a time) are downloaded with `remote_media.download`, the same
  rules as a link pasted on a scene: public addresses only, a TikTok video through yt-dlp, a photo or a video file
  otherwise. A link that fails is reported on its own and the others still come in. The link is kept as the item's
  source. The web's Google Ảnh (also "Ảnh không nền", `tbs=ic:trans`) and TikTok buttons only open a search for the
  product's name in the member's browser; the app never searches or downloads from Google by itself.
- **Cutting a clip into a new item** ("Cắt thành file mới", `POST /api/media/{id}/cut`, `routes_media.cut_to_library`,
  [decision](decisions/2026-11-16-trim-clip-to-library.md)): `length` seconds (1–60) from `start` of a library clip,
  cut with `clips.cut_part` (re-encoded H.264, no sound, short side raised to 576 px) and checked with `check_clip`,
  become a new clip item of the member's own with the folder and at least one tag given and the clip's `source_url`.
  A part past the clip's end, an untagged cut, a photo or a clip whose file is gone is refused, and nothing is stored
  unless the cut passes. The clip itself is never changed or deleted; it is deleted on its own (`DELETE
  /api/media/{id}`, its maker only). Done in the request, like a pasted link's download: one cut is a few seconds.
- **Using an item** (`POST /api/media/{id}/use`) copies it into the scene through the editor's own `_store_photo` and
  `_attach_clip`, with their locks and checks. Thumbnails are a photo, or a clip's frame at one second.
- **Folders are labels** (`media_items.folder`), a folder including its subfolders (whole parts of the path: `Gia`
  takes `Gia/…`, never `Gian`). The web draws them as a tree built from the flat list
  ([folderTree.ts](../web/src/lib/folderTree.ts), [decision](decisions/2026-11-11-media-folder-tree.md)). `GET /api/media` lists every
  folder with its count and the topic group linking it (a linked folder with no item yet too). "Chuyển thư mục"
  (`POST /api/media/move`, one item or a chosen batch), renaming (`POST /api/media/folders/rename`, merging into a
  folder of that name) and deleting a folder (`POST /api/media/folders/clear`, its items to "Không thư mục") change
  only labels, never an item's id or file. A topic group links one folder (`knowledge_topics.media_folder`, at most
  one group per folder): a rename takes the link along, a delete unlinks it
  ([decision](decisions/2026-11-11-media-folders.md)).
- **Tags** (`media_items.tags`, [media_tags.py](../api/src/reels_api/media_tags.py)) say what an item shows, apart
  from its folder: lowercase, no accents, words joined with "-" (whatever is typed is cleaned). `GET /api/media`
  takes `tags=a,b` (items carrying every one, with the folder, kind and search, which matches tags too) and lists the
  library's tags with their counts; `PATCH /api/media/{id}` sets an item's tags, `POST /api/media/tags` adds to or
  takes from a batch, uploads and links take tags for all they add. The Già Mà Khỏe photos are tagged once by name with
  `python -m reels_api seed-media-tags` ([media_tag_seed.py](../api/src/reels_api/media_tag_seed.py), run by hand;
  [decision](decisions/2026-11-11-media-tags.md)).
- **Numbers** (`size_bytes`, `width`, `height` in each item of `GET /api/media`, and `total`, the whole library's
  count): read from the stored file, not kept in the table (a photo's pixels from its header, a clip's size only, its
  length is `seconds`), and cached in the api process as stored files never change. A file that is gone gives nulls.
- **The page** ([MediaLibrary.tsx](../web/src/components/media/MediaLibrary.tsx), [decision](decisions/2026-11-14-media-library-layout.md)):
  the folder tree beside the grid (a tile dropped on a folder moves it, `POST /api/media/move`), "Thêm tư liệu" in a
  drawer, small tiles (size S/M/L, per browser) laid out as one section per folder or as one grid, and a drawer with an
  item's numbers and actions (a clip's "Cắt thành file mới" among them). A scene's picker and a group's tab keep one grid without the sidebar.
- **MCP:** `list_media` (by folder, kind, tags and a search over names, folders and tags; each item with its tags),
  `view_media` (the pictures of up to eight items, so the assistant chooses by looking),
  `add_media_from_links` (with `tags`; a Google Drive file link is fetched through its direct-download address; a failed link has a `reason`), `set_scene_media_from_library`, `cut_clip_to_library` and `delete_media`.

### Render QC

Every render job measures the MP4 it made before saving it ([qc.py](../api/src/reels_api/qc.py)) and stores the
result with it (`videos.qc`, migration 0049): `{"status": "pass" | "warn" | "fail", "checks": [...]}`, each check with
a Vietnamese label and its measure, the status being the worst check's. The thresholds follow the platforms'
delivery specs, as AIEV's QC does:

| Check | Pass | Warn | Fail |
| --- | --- | --- | --- |
| Format | 1080×1920 H.264, 30 fps | fps off by more than 0.5 | another size or codec; no audio track |
| Length | 20–40 s (the channel's; the group's "QC & duyệt" range when set) | outside that range | under 5 s |
| Loudness (EBU R128) | −14 LUFS ± 2 | ± 2–4 LU | beyond ± 4 LU; silent when narration or music is on (only a warning otherwise) |
| True peak | ≤ −1 dBTP | −1 to −0.5 | above −0.5 |
| Black frames (`blackdetect`, ≥ 0.25 s, not within 0.3 s of either end) | none | under 1 s | 1 s or more |
| Frozen picture (`freezedetect`, ≥ 2 s) | none | any | — |
| Dead air (`silencedetect` −45 dB, ≥ 1.5 s) and silence over the last 1.2 s | none | any | — |

The length is judged again whenever the video is read (`qc.rejudge_length`, from `videos.mp4_seconds`) against the
range of the video's group ([qc_config.py](../api/src/reels_api/qc_config.py)), so a range changed later reaches MP4s
already made. QC never fails the render: a measure FFmpeg cannot make is a warning saying so. The video page shows it under the
MP4 ("Kiểm tra chất lượng"), and the MCP assistant reads it after each render (`docs/chatgpt.md`).

### Motion Scenes (HyperFrames)

A "Cảnh động" ([motion.py](../api/src/reels_api/motion.py)) is a scene whose clip is made from HTML + GSAP that an
assistant writes through the MCP tool `set_scene_motion`. The worker renders it with the HyperFrames CLI
(heygen-com/hyperframes, Apache-2.0, pinned in [api/Dockerfile.worker](../api/Dockerfile.worker) with GSAP and
its headless Chrome) into a 1080×1920, 30 fps MP4, which becomes the scene's clip like an upload. FFmpeg then makes
the video as before: HyperFrames never renders the whole video. A "Săn Sale" video is not made of scenes and takes another path: the
`sansale_render` job ([sansale_render.py](../api/src/reels_api/sansale_render.py)) runs `remotion render` on its episode, then
`postfx.sh`, and keeps the MP4 like any render. It first makes the lines of the episode's voice that are missing (one MP3 each, [sansale_voice.py](../api/src/reels_api/sansale_voice.py)) and gives the template the scenes' lengths, the lines and the music ([decision](decisions/2026-12-07-sansale-voice-music.md)). Episode 1 of a Build PC set may start with an intro before the hook (`videos.sansale.episode.intro`, [sansale_intro.py](../api/src/reels_api/sansale_intro.py), [decision](decisions/2026-12-08-sansale-intro.md)).

- **The markup is a fragment** placed inside a 1080×1920 root of the scene's seconds (1–10, plus the crossfades and
  0.2 s so the clip never ends on a held frame). The page loads the image's GSAP from `assets/`, defines a paused
  timeline `tl` the markup adds its motion to, and the template's Be Vietnam Pro font. The scene's photo at the
  time of the request is copied (`motion.photo_key`) and served as `assets/photo.<ext>`, so a transparent product
  photo can move on screen; the clip then takes the photo's place on the scene.
- **It is untrusted.** Before it is stored, `check_markup` refuses document-level and embedding tags, external
  scripts, any URL scheme but `data:`, protocol-relative URLs, `@import`, network, storage, timer and `eval` APIs,
  and the clock and `Math.random` (a render must be the same every time), up to 100 000 characters. The worker's
  Chrome is started through a wrapper (`PRODUCER_HEADLESS_SHELL_PATH`) with `--proxy-server` pointing at a closed
  port, so only HyperFrames' own loopback file server answers; the render's environment sets the proxy variables
  the same way and turns off HyperFrames' update checks, telemetry and optional installs.
- **One job per video**, as always: the request stores the markup with `pending` and queues `motion` with the
  scene; the job renders (10 minutes at most, one Chrome worker, low-memory mode), checks the MP4 with the clip
  rules below, and makes it the scene's clip with the scene's seconds fixed to the motion's (`seconds_auto` off).
  A failed job leaves the scene's photo or clip as it was and keeps the markup for the assistant to fix.
- **The image build proves it works:** `python -m reels_api.motion` renders a short scene during the build, so a
  worker image whose Chrome cannot start never deploys; a failed check prints HyperFrames' own output into the build
  log. Tests use a fake `hyperframes` on PATH.
- **"Cảnh kết Theo dõi & Chia sẻ"** ([outro.py](../api/src/reels_api/outro.py), `knowledge_topics.outro_cta`): when a
  group has the switch on, every way of writing its new videos (hand-written, the team's script job, "Nhân bản",
  "Từ video mẫu", MCP from the group's prompt) ends them on one fixed motion scene of 4.5 s: no on-screen text, the
  narration "Theo dõi và chia sẻ để cả nhà cùng biết thêm điều bổ ích nhé!" and "Ting" at 1.9 s. A last content scene
  whose words ask to follow, share, like, save or comment is deleted first (the outro replaces it), and the script
  prompt tells the AI to write none. In a `hand_written` video only a scene that says nothing else goes (every line
  and sentence of it asks), so a dish with the call joined to its narration stays (`outro.replaces`). Its markup is the same everywhere, so its clip is rendered once: the worker's
  round (`outro.fill`, every minute beside the post checks) queues one `motion` job for the first outro scene still
  without a clip, `motion.attach` keeps that clip at `outro/follow-share-<hash>.mp4` (the hash covers the markup and
  the rendered length), and every outro scene after it copies the kept clip, at once when it is made or in the next
  round. A scene whose outro render failed is not queued again; "Thử lại" on its job does it. Members edit or delete
  the scene like any other; a scene whose motion an assistant rewrites is no longer an outro.
- **"Tiêu đề động"** ([title_motion.py](../api/src/reels_api/title_motion.py), `POST /api/title-motion/{scene_id}`,
  the owner's spec "Tiêu đề động 3 giây", phase 1 for the "Sức khỏe" groups): the title scene becomes a 3 s motion scene where
  the photos of the listed scenes (content scenes without the outro and a closing call to action; a clip gives its
  frame at `video_start`) pop in one by one, the last hidden behind "?". The layout is chosen from the number of
  listed scenes and the video's "Loại nội dung" (`grid` 2–6, `strip` 7–10, `ring` for "X + N" titles with 5–9 dishes,
  `warn` for "tránh"; `layout`, `labels`, `hidden_label` and `count` in the body override it). The slot photos are
  cut to their box and packed into one JPEG atlas that the markup shows as `assets/photo.jpg`, so HyperFrames, the
  render machines and the render core are unchanged. The hook stays the scene's own text box, moved to (540, 400);
  the scene's sounds follow the slots (`title_motion.sync_title_sfx`, the video option `title_sfx`): `reveal_ting`
  (default) is one soft `ding` at each slot's pop-in second (`scenes.motion.title.reveal_times`, else read from the
  script's `tl.from(".sN", {scale|opacity…}, t)` lines; no whoosh, rise or other sound; a ting closer than 0.15 s to the
  one before, or in the last 0.1 s of the scene, is skipped; the render plays each 3 dB under "Nhỏ", `gain_db`),
  `manual` leaves the scene's sounds alone, `off` leaves none. While the scene shows "Cổ điển" it has no tings (switching
  to it drops them, switching back to "Động" places them again; the member's own sounds stay). The rows carry `origin` (`manual` or
  `auto_title_reveal`) and `slot_index`; adding, changing or removing a sound of the title scene by hand switches the
  video to `manual`. Content scenes are not touched. `scenes.motion` carries `title` (layout, labels, count,
  `reveal_times`) and `classic` (the photo
  or clip the scene showed, kept by `motion.attach`), so `POST /api/title-motion/{scene_id}/mode` (`classic` or
  `motion`) switches without a render. The scene payload's `title_motion` says layout, count, `mode`, `ready`,
  `pending`. Words the hook must not use (chữa, khỏi bệnh, hơn cả thuốc, thần dược, giải độc cực mạnh, kéo dài tuổi
  thọ, 100%) come back as `warnings`. The hook (`hook_lines`, its narration `hook_voice` with the numbers in words) is written when the title is empty or the body has
  `write_hook`: "LO [nỗi lo]? / ĂN N [món] NÀY", "[món chính] + N LOẠI / SỐ N ÍT AI BIẾT" or "[nỗi lo] / TRÁNH N MÓN NÀY",
  the worry being the plan idea's `pain_group` and the dishes' word found in the video's topic (`noun_of`). Each slot is cut around the dish (`subject_centre`: the sharp, colourful part of the photo, a heuristic, no object
  detector) unless a member set `focus`. `slots` ("Ảnh các ô": `from_scene`, `label`, `focus` per slot, kept in
  `motion.title.slots` and reused by a rebuild) take a slot's photo from another scene, rename it or aim its crop; the
  web panel renames and takes a photo of its own for a slot from an upload, a pasted photo or link, the library or
  Google Ảnh (`POST /api/title-motion/{scene_id}/slots/{index}/photo`, `photo-link`, `photo-library`: kept in the
  slot's `image_key`, shown from the next build; `GET` the same path serves it for the slot's thumbnail, `DELETE`
  removes it so the slot follows its scene again). The payload's `title_motion.slots` lists, per slot, `photo_url` and
  `from_scene`. The Chrome extension's photos go to the slot last searched from (`googleExtension.ts`, ten minutes). The Page's default (`brands.title_style`, migration 0122, "Kiểu tiêu đề video của Page" beside the logo switch
  on Cài đặt › Page): "classic" makes a title built for the first time keep showing its own photo or clip
  (`motion.attach`), the member switching to Động on the video; a rebuild keeps the member's choice. The slots start 40 px under the hook's text box (`hook_bottom`, `top_for`: 640 for two lines, lower for a taller
  hook, never below 1000) and fill what is left down to y 1680 (`SAFE_BOTTOM`), between 60 px side margins with 30 px gaps: tiles are never taller than wide, a grid that cannot fill the height is centred, the details (badge, name, "?") scale with the tile and a long name shrinks to one line (grid tiles and dải rows alike); the ring's bubbles take the biggest size that touches neither the main dish nor each other (names wrap to two lines, "X + " dropped); the slots' atlas is cut at 2× the tile size; the layout is "Tự động" (chosen from the number of dishes and the title, see `choose_layout`) or the member's pick from the select beside "Dựng lại tiêu đề" (`layout` in the build body); what was asked for is kept as `motion.title.requested` and offered again on a rebuild; a changed hook needs "Dựng lại tiêu đề". The thumbnail (`videos.refresh_thumbnail`), the card's poster and the Facebook cover of a motion
  title come from its settled frame at 2.6 s (`videos.title_poster_second`), not from frame 0, which is nearly empty. The same second is the cover on TikTok (`video_cover_timestamp_ms`, direct posts only: a draft carries no
  `post_info`), Instagram (`thumb_offset`) and YouTube (`thumbnails.set` after the upload, which YouTube allows on verified
  channels only: a refusal is logged and the upload stands); `videos.motion_cover_second` is None for any other title,
  which keeps each platform's own pick. A Săn Sale video has a designed cover image instead (`sansale_render.render_cover`,
  its thumbnail; Facebook and YouTube are sent it, `POST /api/sansale-cover/<id>` replaces it; [decision](decisions/2026-12-10-sansale-cover-still.md)).
  Not checked
  yet: video 259 against the owner's sample ([decision](decisions/2026-11-23-title-motion.md)).

### Scene Video Clips

A scene may hold an uploaded video clip instead of a photo
([clips.py](../api/src/reels_api/clips.py)). The UX rules are in
[ux-guidelines.md](ux-guidelines.md#video-scenes).

- **Upload:** one file per request to the scene. MP4/MOV and WebM, with H.264, HEVC, or VP9 video,
  1–60 s long (a longer file keeps its first minute, cut without re-encoding, as a clip from a link does), at least 576 px on the short side (576×1024 is the smallest 9:16 clip) and at most 4096 px on the long side, up to
  50 MB. The web worker on Cloudflare holds the whole request in memory (128 MB) and Cloudflare
  refuses requests over 100 MB, so the limit stays well below both. The upload is spooled to a
  temp file, never held in memory, and checked before any row is locked.
- **Container from the bytes:** `ftyp` at byte 4 means MP4/MOV and is forced with `-f mov`. The
  EBML header means WebM and is forced with `-f matroska`. Anything else is refused before
  FFmpeg runs, so a playlist or concat file can never make FFmpeg open other files. `ffprobe`
  and frame extraction run with an argument list and a 30 s timeout, which is why the api image
  installs Debian's FFmpeg, as the worker image does. Every video stream in the file must pass the
  codec and size checks, and the preview frame is taken from the first one (`-map 0:v:0`), as the
  render does. A huge extra stream therefore can never be decoded in the api. Headers can still
  lie (an H.264 stream may switch to a huge size partway through), so both the preview frame grab and
  the render pass `-max_pixels` (4096×2304) before the clip's `-i`. The decoder then refuses larger
  frames instead of allocating gigabytes.
- **Stored data:** the scene's `video_key`, `video_seconds` (the video stream's own length,
  because the container's is the longest stream, often a longer audio track), `video_start` and
  `video_speed` (0.5–2, migration 0022; every older scene is 1).
  Uploading a clip clears the photo, uploading or choosing a photo clears the clip, and the
  replaced file is deleted after the commit. A new clip starts at 1× and sets the scene's seconds to its length
  minus the 0.2 s it plays into each crossfade (one for the title, two for a content scene), in
  tenths, between 1 and 10 s. The start time must leave at least 1 s of clip. A clone rewrites every scene, so it
  starts without the source's clips.
- **Trim:** the editor's "Cắt video" dialog picks a start, an end and a speed on the clip and saves
  `video_start`, `video_speed` and `seconds` in one `PATCH /scenes/{id}`, with the seconds the part
  divided by the speed, less its crossfades; the api checks them as for typed values.
- **Split:** "Tách cảnh" in the preview calls `POST /scenes/{id}/split` with `at`, seconds into a content scene
  (1 s to `seconds` − 1 s; the title scene is refused). The scene keeps its text, voice text and narration and
  lasts `at` seconds; a new scene right after it (the later scenes move down one place) lasts the rest, with no
  text or voice text (so it is silent), the same keywords and image prompt, and its own copy of the photo or clip:
  a clip keeps its speed and starts `at` × speed later. Both parts have "Tự khớp lời đọc" off. Undoing it deletes
  the new scene and puts the first part's seconds back. The new scene keeps the colour and cuts in
  (`transition` "cut"), since the same picture goes on.
- **Effects:** `scenes.transition` (the transition into the scene; null: the video's `options.transition`) and
  `scenes.color` (a colour preset; null: as shot), migration 0037, both named presets of
  [effects.py](../worker/src/reels_render/effects.py) set by `PATCH /scenes/{id}` (null clears; the title scene
  refuses both). The job writes them into the scene's script entry only when set, and they join the render
  fingerprint only when set, so MP4s made before stay current. In the graph each boundary takes the scene's own
  `xfade` (a "cut" among transitions is a one-frame fade at the crossfade's offset, so the length and narration
  timing stay the timeline's; when every boundary is a cut the scenes are joined with `concat` as before), and a
  colour is one more filter step on the scene's picture before its text box is overlaid. The colour presets'
  filter chains are adapted from AIEV (MIT, notice in `effects.py`).
- **Video effects ("Hiệu ứng"):** `options.color_look`, `auto_brightness`, `normalize_scenes`, `grain` and `vignette`
  ([grade.py](../worker/src/reels_render/grade.py), [decision](decisions/2026-12-02-video-effects.md)), all off by
  default. `graph._graded` puts them on each scene's picture before its text box (brightness, normalize, colour look
  or the scene's own colour, vignette, grain); `render.scene_gamma` measures each scene (photo mean, clip median YAVG)
  when `auto_brightness` is on. Grain encodes at CRF 18 with a rate cap. `render_nodes.options_dict` sends each only when
  on. The team's saved sets are `app_settings.effect_presets` (`routes_effect_presets.py`). On an "MP4 tải lên" video
  `finish.finish_mp4` puts them on the sent file's picture before the texts and measures its brightness at each export
  ([decision](decisions/2026-12-02-video-effects-on-uploads.md)).
- **Cover stickers:** the MCP clip flow adds sticker layers over a blurred patch the scene's text leaves showing (start 0, 60 s, no entrance, one of `mcp_server.COVER_STICKERS`), which is how they are found and replaced when the blur is drawn again ([chatgpt.md](chatgpt.md)).
- **Layers:** `scene_layers` (migration 0038; one row per text, sticker or photo layer, deleted with its scene) holds
  `kind`, `text` or `sticker`, `start` (seconds into the scene), `seconds`, `x`/`y` (the centre), `size`,
  `style` and `animation`, all named presets of [layers.py](../worker/src/reels_render/layers.py), and `position`
  (laid on in that order). [routes_layers.py](../api/src/reels_api/routes_layers.py) under `/api/layers` adds
  (`POST`, with `scene_id`; refused on the title scene), changes (`PATCH /{id}`, any field but `kind`) and removes
  (`DELETE /{id}`) one layer under the video's lock, each returning the video like the scene endpoints, and draws
  `GET /{id}/image.png` (and `/stickers/{name}.png` for the picker) with the render core's own `render_layer`, so
  the studio's phone shows the exact picture. The scene payload lists its layers with that URL, versioned by
  what is drawn. The job writes them into the scene's script entry and they join the render fingerprint, both only
  when a scene has any. "Tách cảnh" moves the layers starting after the cut to the new scene, at the same moment.
  The render draws each picture once, loops it (`-loop 1 -t end`) so the entrance can fade its alpha in, and lays
  it on after the captions with `overlay` enabled between its start and its end (cut at the scene's end); a slide
  moves the overlay's x or y over the same 0.3 s.
- **Photo layers ("Ảnh món"):** `kind = "photo"` shows its scene's own photo (`scenes.image_key`, so every way of
  choosing a scene's photo chooses it), with `style` its frame (`rounded`, `circle`, `square`, or `plain` for a
  photo already cut out) and `size` its width (35, 48 or 65% of the frame), drawn by `layers.render_photo` with a
  6 px white edge and a soft shadow. Only a `single` video takes one, one per content scene, for the whole scene by
  default (`seconds` 60, stopped at the scene's end), left and right by turns. On a slide video it is kept, left out
  of the render and of the fingerprint. The render job copies the scene's photo into the script's layer as
  `image`; a photo layer whose scene has no photo blocks the render. A machine on older code refuses such a video:
  `backdrop` is sent to it only when on, as an option it does not know.
- **Inset photos ("Ảnh chèn", `style = "half"`):** a photo layer with `style = "half"`, only on a `single` video
  (2026-11-09): the api refuses one on a slide video, and one kept from switching is left out of a slide video's render
  and fingerprint, like "Ảnh món". It shows its scene's photo (`videos.layer_photo_key`), so the scene's picture tools
  find and edit it, unless it has a photo of its own, `scene_layers.image_key` (migration 0063; a copy, deleted with the
  layer or its scene; `own_image` in the payload), which only the api's ways in give it now: the web's "Ảnh chèn"
  block lost its Tải lên, Kho, Tìm and AI buttons (2026-11-12, scene card layout) and offers "Dùng ảnh của cảnh" for
  an inset that has one.
  **Full width** ([decision](decisions/2026-11-29-inset-full-width.md), on the last scene too since
  [this one](decisions/2026-11-29-inset-on-last-scene.md); migration 0143): with
  `scene_layers.inset_layout` `auto` or `manual`, on any content scene, the photo lies across the frame
  under the scene's text. `reels_render.inset.plan_inset` is the one geometry, from the photo's size, where the text box
  ends (`videos.inset_text_bottom` in the api, the drawn box in `render.py`; 0 without text or with "Cộng dồn"),
  `inset_gap_px` and `inset_width_pct` (null: the video's options of the same names, 86 px and 100%), `inset_fit`
  (`auto_crop` cuts at most 20% of the height, else shrinks; `no_crop` only shrinks), `inset_crop_pct` (null: the
  middle) and, when `manual`, `inset_top_px`; the room is never under 320 px. `render_inset` draws it with square
  corners at 1080 px, rounded when narrower. `PATCH /api/layers/{id}` with any `inset_*` field lays an older square
  out (`inset_top_px` makes it `manual`, `inset_layout: "auto"` lets the top go, `null` is the square again). The
  payload's `inset` (null for a square) carries the resolved values, `box`, `case`, `text_bottom` and the whole photo
  (`GET /api/layers/{id}/photo`) for the page to cut it while dragging (`preview/inset.ts`, kept in step by hand);
  A laid-out inset never moves the text, adds its resolved values to the
  fingerprint, and warns when its room is under 320 px or it is enlarged more than 2×. A render machine gets the
  option `inset_layout` only when one is used. The scene preview draws it, over the title scene's picture.
  **The square** (a null layout): `scene_layers.height` percent of the frame's height on each
  side ("Cỡ ảnh", migration 0078; 30–45%, 32% = 614 px for a new one, so always narrower than the 1080 px frame), with
  rounded corners and no border (`layers.render_half`: scaled to cover, cut in the middle; 2026-11-12, replacing the
  edge-to-edge strip with faded edges), centred across, so only `y` (its centre: 307 flush with the top edge, 960 in
  the middle, 1613 flush with the bottom edge at 32%, re-anchored to the same edge when `height` changes), `height`,
  `start` and `seconds` change: the api forces `x` to
  540 and clamps `y` on every save, and ignores `size`, `style` and `animation` (stored as `medium`, `half`, `none`).
  `POST /api/layers/half-photo` with `scene_photo` (turning "Ảnh chèn" on, and the assistant's way,
  `link_scene_photo`) adds one showing the scene's photo, turns an "Ảnh món" into one, or lets one's own copy go;
  `media_id` (the library), `url` (a photo's link, also what the block's "Tìm" sends) and
  `POST /api/layers/half-photo/upload` give it a photo of its own, replacing the one it shows (an older copy of its own
  is deleted) and keeping its place and size (its cut goes back to the middle). A new one is `inset_layout` `auto`,
  with its square's fields flush with the bottom edge (`y` 1613, `height` 32), `start` 0
  and `seconds` 60, so it shows with the scene's narration until the next scene; never on the title scene, one photo
  layer per scene. A script gives each scene that names a dish one (`videos.half_layer`); without a photo it blocks the
  render. "Ảnh món" is no longer made by the web, but older videos keep and render theirs. It joins the fingerprint
  with its own `image_key` when it has one. The job copies its photo as `inset-NN.ext`; the render lays it in the
  scene's own chain (`graph.InsetInput`, its inputs after the layers'), over the picture after its zoom and colour and
  under the scene's text box, so captions, text and sticker layers stay on top; its seconds are counted in the scene's
  own picture, which starts `clip_lead` before the scene; `InsetInput.left` centres it across. The studio and the
  scene cards draw it inside the scene's picture, under the box; it is dragged only up and down (on the studio's phone,
  and in the card's "Chỉnh vị trí" window), snapping to its edges and the middle within 40 px while dragged. A machine on older
  code refuses the style rather than drawing it wrong. The assistant adds one with `add_layer` (`kind` "photo").
- **Cards ("Thẻ", `style = "card"`, 2026-11-15):** a photo layer with a picture of its own (a screenshot of a Threads
  post), on a slide video as on a backdrop ([decision](decisions/2026-11-15-threads-card-reveal-voice.md)). It is
  kept whole (`layers.render_card`: never cut or stretched, its own transparency kept), `scene_layers.height` percent
  of the frame's width wide (50–100, 90 for a new one), scaled down narrower when that would make it taller than
  1500 px, centred across and hung from its top edge: `y` is that edge (220 for a new one), clamped so it stays in the
  frame (`layers.card_corner`). The api forces `x` to 540 and changes only `y`, `height`, `start` and `seconds`.
  `POST /api/layers/card` (`media_id` from the library or a photo `url`; `top`, `width`) or `POST /api/layers/card/upload`
  (a file from the computer) adds the scene's one card or
  replaces its picture, keeping its place and size; never on the title scene. It is drawn in the scene's own chain like
  an inset photo (`Layer.inset`), under the text box, and the scene preview (`/scenes/{id}/preview.jpg`, the
  assistant's `view_scene`) draws it whole under the text. The job copies its picture as `card-NN.ext`.
  **"Hiện dần"** (`PUT /api/layers/card/reveal`, `scenes.reveal`): 2–12 parts, each where it ends, as the row of the
  card's picture (`cut_y`, the assistant's) or a fraction of its height (`until`, the studio's click), the last part at
  its bottom, and the words read while it comes in (kept as each part's `text`, sent back in the steps for the studio); the scene's narration
  becomes the parts' words in order. `videos.reveal_steps` times each part: the narration is one MP3 with no word
  timings, so a part comes in at the voice lead plus the narration's length times the share of words before it
  (without narration, the scene's seconds the same way); the first from the scene's start. The render job lays the
  card once per part (`jobs.reveal_layers`): the whole picture with the rows below the part cleared, from the part's
  start to the card's end, so each lands at the same size and place over the one before and the card grows down while
  what is shown stays put. `reveal` joins the fingerprint only when set; a new card picture or removing the card drops
  it. The layer payload carries the steps (`reveal`) and the studio's phone clips the card to the part shown.
- **Sound:** `scene_sounds` (migration 0039; `sound`, `start` into the scene, `volume`, deleted with its scene),
  `scenes.music_level` and `videos.music_start`, all named presets or bounded numbers of
  [sounds.py](../worker/src/reels_render/sounds.py). [routes_sounds.py](../api/src/reels_api/routes_sounds.py)
  under `/api/sounds` adds, changes and removes one sound under the video's lock and serves
  `/library/{name}.mp3`, made once per api process by the render core's `make_sound`; `music_level` is set by
  `PATCH /scenes/{id}` and `music_start` by `PATCH /videos/{id}`. The job writes the sounds and the level into
  the scene's script entry when set and passes `music_start` to `render_video`; each joins the fingerprint only
  when set. "Tách cảnh" moves the sounds after the cut like the layers and copies the level. In the graph each
  sound is its own source filter (`aevalsrc`/`anoisesrc`), delayed to its second, padded to the video's length and
  added with amerge + pan after the narration; a scene's level is a `volume` expression on the music over its
  seconds, and the song's start an input seek (`-stream_loop -1 -ss`).
- **Notes:** `video_notes` (migration 0040; `at` seconds from the video's start, `text`, `status` open → sent →
  done, the AI's `reply`, who wrote it) and `knowledge_topics.revise_prompt`. [routes_notes.py](../api/src/reels_api/routes_notes.py)
  under `/api/notes` adds a note at a second within the video (any member, in any mode: a note changes nothing),
  changes or removes one that is not with the AI, and `POST /send/{video_id}` queues one `revise` job for every
  open note (refused while another job runs) and marks them sent. The job ([revise.py](../api/src/reels_api/revise.py))
  calls the team's LLM once (twice when the answer is unusable), applies what the rules allow and answers each
  note; a failed job opens its notes again. The video payload lists the notes with the scene playing at each.
- **Edit templates:** `edit_templates` (migration 0041; a name and the template as JSON) and each member's own
  `users.edit_template_default` ("app", a template id, or null; migration 0065, which dropped the team's app setting
  of the same name). [routes_templates.py](../api/src/reels_api/routes_templates.py)
  under `/api/edit-templates` lists them (the app's own first, each with Vietnamese summary lines) with the signed-in
  member's `default`, saves one from a video, renames (its maker only, 403 otherwise), removes (its maker only, also clearing it as any member's default; each template carries `members_using`, how many members chose it, and its groups for the warning), sets the
  member's own default, and `POST /apply` puts one on a video under its lock. `autoedit.apply_default` runs after the
  script or clone job writes the scenes and after "Tự viết", with the template `autoedit.chosen_template` picks:
  the one chosen on the video itself › its topic group's › its maker's own (none when the maker is unknown) › none.
  `videos.edit_template` (migration 0066) keeps the template the video wears (`{id, name, source, data}`, `source`
  being `video`, `group` or `member`; the payload shows all but `data`): `autoedit.put`, used by every apply, first
  takes the sounds and end layers of the one it wore off, so another template replaces it rather than piling on
  (transitions and colour are replaced as before), and a template chosen on the video (`POST /apply`, or MCP's
  `apply_template_to_video`) is put back when its scenes are written again. The listing tags each template with the
  groups that hold it (`topics`); `PATCH /api/knowledge/topics/{id}` takes `templates` and `edit_template_default`. A template's end layers never go on a last scene that has
  text or narration of its own: that is the script's call to action, so only the template's other parts apply. The studio's undo of an apply deletes the layers and sounds it added and patches each scene's
  transition, colour and music level back. `videos.ai_effects` (migration 0042) keeps "AI gợi ý hiệu ứng"; the
  script job then appends `autoedit.EFFECTS_FORMAT` to its prompt and `autoedit.apply_ai_effects` puts the
  answer's per-scene `effects` on after the default template, leaving out anything outside the presets.
- **Speed:** `seconds` stays the scene's length on screen. The scene takes
  (seconds + crossfades) × speed of the clip, since the crossfades play at that speed too. The
  start time's limit does not change with the speed: a part past the clip's end only warns.
- **Preview:** the scene preview and, for the title scene, the thumbnail are drawn from the
  clip's frame at the start time, taken with the same input seeking as the render. The editor
  plays the stored clip through the login-protected `/api/scenes/{id}/video` endpoint.
- **Places ([layout.py](../worker/src/reels_render/layout.py), [decision](decisions/2026-11-28-safe-layout.md)):** the render's
  `layout_profile` (`balanced` or `universal`) holds the text's edges, the captions' floor and the logo's place.
  `layout.place_box` starts a text nobody placed at `text_top_min`; `layout.caption_top` puts captions on the floor;
  `layout.logo_box` keeps a video's own `logo_position` / `logo_size` inside the side edges and between
  `LOGO_TOP_MIN` and the captions' floor. `layout_profile` is always sent
  to a render machine, so one on older code refuses the video. The api sends the page the video's `layout` and each
  scene's `text_area`, and QC warns when the logo covers a scene's text.
- **Text box place:** a scene may carry `text_position` ([x, y], the box centre); `layout.place_box`
  centres the box there inside the profile's edges (the title only moves up and down), and without it the box
  starts at the top. The api writes each scene's effective place (its own, else the
  video's for its kind: `text_position` in the options for content scenes, `title_text_position` for the
  title, whose x is always the frame's centre) into the script and into the MP4 signature only when
  there is one. Neither video-wide place affects the other, and the title's is set through the api and
  the assistant's `set_video_options`, not on the page yet.
- **Script input:** a scene has `video` (path relative to the JSON), `video_start` and optionally
  `video_speed` (0.5–2, default 1) instead of `image`. A scene with both is a validation error, and
  stock search never runs for a clip scene. `"video_loop": true` ("Lặp clip", sent only when on) cuts the clip at
  its start first (`trim_loops`, like the backdrop) and loops it with `-stream_loop -1` instead of holding its last
  frame; such a video goes to a render machine with the `clip_loop` option, so a machine on older code refuses it.
- **Filter graph:** the clip is passed with `-ss <start>` before its `-i`. Its chain replaces the
  photo chain: `setpts=PTS-STARTPTS,fps=30,scale=1080:1920:force_original_aspect_ratio=increase:out_range=tv,
  crop=1080:1920,format=yuv420p,setsar=1,tpad=stop_mode=clone:stop_duration=<clip seconds>,
  trim=end_frame=<clip frames>`.
  - It has no `zoompan` and no prescale.
  - At a speed other than 1× the first filter is `setpts=(PTS-STARTPTS)/<speed>`; at 1× the graph
    is unchanged.
  - `fps` comes right after it, so variable-frame-rate phone footage, and a clip at any speed,
    becomes constant 30 fps.
  - `tpad` holds the last frame when the clip ends early, and `trim` cuts the clip to the
    timeline's exact frame count, so crossfade offsets stay frame-exact.
  - No `setpts` follows `fps`: in FFmpeg 7.1 (the worker image) `setpts` marks the frame rate
    unknown (1/0), and `xfade` then refuses to join the clip to a 30 fps scene.
  - The clip's audio stream is referenced only when the scene has `"video_sound": true` ("Tiếng gốc",
    2026-11-07): `[<clip input>:a]atrim=start=<lead × speed>,asetpts=PTS-STARTPTS[,atempo=<speed>]`, padded or cut
    to the scene's exact samples and laid on the narration's track (added to the scene's narration when it has
    one), so the music ducks under it like under a voice and QC expects sound. `<lead>` is half a crossfade
    (0.2 s) for a content scene unless every boundary is a hard cut, because the clip's picture starts that much
    before its scene. A clip without a sound track renders silent with a warning. Otherwise the clip's sound is
    never used, and the graph is the one it always was.
  - A scene with `"words"` (`[{text, start, end}]` in the clip's own seconds) and its sound heard gets
    captions timed by those words (`captions.plan_word_captions`) instead of the narration's estimate: each word
    is placed at `scene start − lead + (word − video_start) / speed`, words outside the scene are left out.
- **Checks:** a missing clip blocks the render, as a missing photo does. A scene that needs more
  than the clip left after its start only warns. The scene's length counts its narration plus
  0.2 s for each crossfade next to it, times its speed.
- **Fingerprint:** the clip's key and start time join the MP4 fingerprint only for a scene with a
  clip, and its speed only when not 1×, so MP4s rendered before clips or speeds existed stay current.
- **Not handled:** HDR footage (iPhone HEVC HLG) is converted without tone mapping, so it looks
  washed out. Members should film in SDR.

## External Integrations

| Service | Use | Notes |
|---|---|---|
| LLM (Claude and other providers) | Script generation, cloning and learning from a sample video, whose stills it is sent as JPEG images (Anthropic image blocks, OpenAI-style `image_url` data URIs) (built); drafting Knowledge Base content (planned) | Called only from the worker ([llm.py](../api/src/reels_api/llm.py)), with the provider the team chose on `/settings/ai`. Claude goes through the Anthropic SDK (default model `claude-sonnet-5-5`, with the server-side refusal fallback enabled); OpenAI, Gemini, DeepSeek, OpenRouter, Groq, xAI, Qwen, Ollama and a custom provider go through the OpenAI-compatible `POST {base URL}/chat/completions` with one user message and no `max_tokens`. An answer cut off by the model's length limit fails the job at once instead of being asked again. "Kiểm tra kết nối" calls `GET /models` (no tokens) from the api. Every call is logged with the provider, model and token counts. With nothing set on the page, Claude is used with `ANTHROPIC_API_KEY` / `CLAUDE_MODEL`. Knowledge drafting will use web search so it can return source URLs. |
| ElevenLabs | Scene narration in the render job | The premade "Adam" voice by default, model `eleven_v3` with `language_code: vi` (`eleven_multilingual_v2` does not speak Vietnamese). Voice and model are configurable; the key comes from Cài đặt › AI và nguồn tư liệu (encrypted, `source_keys.py`) or else `ELEVENLABS_API_KEY`. Paid per character, so each scene's MP3 is stored and reused. Speech-to-Text (`scribe_v2`, word timestamps, [stt.py](../api/src/reels_api/stt.py)) writes down a sample video's words once, in the `learn` job, with the same key; the language is detected. |
| VieNeu | Scene narration, for a video whose voice is a VieNeu one | Its OpenAI-compatible `POST /v1/audio/speech` (`model: vieneu-v4`, MP3 back in the response) at `https://api.vieneu.io/api`, bearer key from Cài đặt › AI và nguồn tư liệu (encrypted, `source_keys.py`, name `vieneu`) or else `VIENEU_API_KEY`. The voices come from `GET /v1/voices?engine=v4` and are offered only once a key is set; the app stores them as `vieneu:<VieNeu voice id>` in `videos.options.voice_id`, which is how [tts.py](../api/src/reels_api/tts.py) picks the service. Same reuse of made MP3s and the same FFmpeg tempo as ElevenLabs. |
| Gemini TTS | Scene narration, for a video whose voice is a Gemini one | `POST /v1beta/interactions` (model `gemini-3.8-flash-tts`, `response_format: {type: audio}`, `generation_config.speech_config: [{voice}]`) at the same host and key as the AI photos (`IMAGE_GEN_API_URL`, the Gemini key of Cài đặt › AI và nguồn tư liệu or `IMAGE_GEN_API_KEY`); the answer is JSON whose last audio block is a base64 WAV (24 kHz mono), turned into MP3 with FFmpeg. The language is detected from the text and the text is read verbatim (no style note). The 30 prebuilt voices are a fixed list in [tts.py](../api/src/reels_api/tts.py) (no call), offered once the key is set, stored as `gemini:<voice>` in `videos.options.voice_id`. Same reuse of made MP3s and FFmpeg tempo as the others. The free tier limits requests per minute and per day (about 10 and 100 reported, not published): a per-minute 429 is waited out (3 times, 20 s) and the call repeated, the daily one fails the job at once with its reason. Each scene read is counted in `ai_service_calls` (below) for the usage line on Cài đặt › AI và nguồn tư liệu. |
| Google Cloud Text-to-Speech | Scene narration, for a video whose voice is a Google one | `POST /v1/text:synthesize` at `https://texttospeech.googleapis.com` (`audioEncoding: MP3`, the language taken from the voice name, at most 5000 bytes of text, refused before the call when longer; the MP3 comes back base64 in `audioContent`), the API key sent as the `X-Goog-Api-Key` header (never in the URL), from Cài đặt › AI và nguồn tư liệu (encrypted, `source_keys.py`, name `google_tts`, with backup keys like the other narration services) or else `GOOGLE_TTS_API_KEY`. The voices come from `GET /v1/voices?languageCode=vi-VN` (Standard, WaveNet, Neural2, Chirp3-HD) and are offered only once a key is set; stored as `google:<voice name>` in `videos.options.voice_id`. Google's own `speakingRate` is not used: the same FFmpeg tempo and reuse of made MP3s as the others, the signature naming `google-tts-v1`. Paid per character by the key's Google Cloud project past a monthly free tier per voice kind (Standard and WaveNet 4 million characters each, Neural2 and Chirp-HD 1 million each), and Google has no switch to stop there, so [google_tts_quota.py](../api/src/reels_api/google_tts_quota.py) counts the characters Google read, by kind and Vietnam calendar month (`app_settings.google_tts_usage`), and while "Chỉ dùng mức miễn phí" is on (the default, `google_tts_free_only`) refuses a scene's narration before the call when it would take its kind past 90 % of the free tier; a kind with no known free tier is refused while it is on. |
| Facebook Reels Publishing API | Posting a video to the team's one Page | Called only from the worker ([facebook.py](../api/src/reels_api/facebook.py)). Pages are connected on `/fanpages` by pasting a token, so there is no OAuth screen. A user or system user token is swapped for each Page's own token through `/me/accounts`, and that token is what is kept. Once the reel is live or scheduled, the publish job sets its cover to the first frame of the MP4 it holds (the title scene) with `POST /{video_id}/thumbnails` (`source`, `is_preferred=true`); a cover that cannot be made or is refused is only logged, and Facebook keeps the frame it picked. A post's numbers come from Video Insights, `GET /{video_id}/video_insights` (lifetime `fb_reels_total_plays` as views, `post_video_social_actions` for shares and comments, `post_video_likes_by_reaction_type` summed as reactions), which needs `read_insights` on the Page's token; `facebook.reel_insights` alone knows these names. All of them go in one call, which Meta fails whole with code 100 when it has retired any one of them (`post_impressions_unique`, June 2026). After a code 100 each metric is asked alone, a refused one comes back null and is logged, and only a reel whose every metric is refused reads as gone ("Facebook không còn reel này hoặc chưa có chỉ số"). A post's affiliate comment is written with `POST /{video_id}/comments` and edited with `POST /{comment_id}` (`pages_manage_engagement`); before a member's retry of an attempt whose answer was lost, `GET /{video_id}/comments` (`pages_read_user_content`) looks for one the Page already wrote. Visitors' comments are read with `GET /{video_id}/comments?filter=toplevel` (newest 100, each with its replies' authors, so an answer made on Facebook counts; Facebook answers code 100 both for a reel it no longer has and for one the token may not read, so `GET /{video_id}?fields=status` decides which the member is told); a reply to one is `POST /{comment_id}/comments` with the Page's token (`pages_manage_engagement`), sent in the MCP request itself (`comment_replies.py`); the app hides none. A Page's daily numbers are `GET /{page-id}/insights?period=day`, one metric per call so a retired one loses only its number: `page_media_view` (views), `page_total_media_view_unique` (reach), `page_post_engagements`; `facebook.PAGE_METRICS` alone knows the names. Each Page's token is checked by reading `GET /{page-id}?fields=name,followers_count` with it (`facebook.page_info`), which needs `pages_read_engagement`. |
| Stock photos (Pexels, Unsplash, Pixabay, Wikimedia Commons, Openverse) | The web editor's "Chọn từ kho ảnh" picker switches between five sources, listed by `GET /stock/sources?video_id=` in the video's topic group's order ("Thứ tự nguồn ảnh", `knowledge_topics.stock_order`, set on Kho kiến thức; null, as for a new group, means the app's order: Pexels, Unsplash, Pixabay, Wikimedia, Openverse; sources missing from a group's list follow in the app's order). Keys of Pixabay, Pexels and Unsplash (and Gemini) come from Cài đặt › AI và nguồn tư liệu, encrypted, or else `.env` (`source_keys.py`); a source without its key is listed with `missing_key` and shown greyed out ("chưa cấu hình key"), and searching it says so; a source turned off is left out. Pexels: vi-VN locale, portrait. Unsplash ([unsplash.py](../api/src/reels_api/unsplash.py)): Search API with the Access Key in a header, its "regular" 1080-wide file; its `download_location` is called when a photo is used (Unsplash's API terms); out of calls it answers 403 "Rate Limit Exceeded", reported as "Hết lượt Unsplash", apart from a bad key. Wikimedia Commons ([wikimedia.py](../api/src/reels_api/wikimedia.py)): MediaWiki search in the File namespace with `filetype:bitmap`, no key, a User-Agent naming the app; JPG/PNG/WebP only, the 1280-wide thumbnail; every free licence is taken, and a photo whose licence asks for credit (CC BY, CC BY-SA...) carries `{license, author, page, source, line}`, kept on the scene (`scenes.image_credit`, with the photo's url) and shown as "Cần ghi nguồn khi đăng" and a pre-render warning until another photo replaces it. Openverse: no key needed; optional registered OAuth credentials raise its rate limits; CC0 and public-domain-mark works only, filtered in the query and again per result. The picker opens each source in the language it indexes: the scene's English terms for Pexels/Unsplash/Pixabay, its Vietnamese terms for Wikimedia/Openverse. "Tìm ảnh" takes the next result from one source, the first usable one of the group's order unless the member picks another from the arrow beside it (`POST /scenes/{id}/find-image?source=`), reading the keyword list in that source's language with the other list as fallback; the CLI's stock search stays Pixabay-only. A chosen photo from any source is re-checked against that source's results (searched with the same orientation), downloaded by the api and stored with the scene, like an upload; the grid's thumbnails are only shown. Filters (`orientation` = vertical by default, square or all; `hide_used`): each source is asked for the shape where it can (Pixabay `orientation=vertical`, Pexels `portrait`/`square`, Unsplash `portrait`/`squarish`, Openverse `aspect_ratio=tall`/`square`; Wikimedia cannot be asked) and results whose size is known are checked again by shape and dropped when the served file's short side is under 640 px; photos another scene of the video shows (by `image_source`) are hidden, and "Tìm ảnh" never picks one. Pixabay's search cache is kept per keyword and orientation. A Cloudflare bot-check page in front of Pixabay (HTML instead of the API's text) is reported as the network being blocked, not as a rate limit. After a script or clone job, a `photos` job ("Tự tìm ảnh", [auto_photos.py](../api/src/reels_api/auto_photos.py), on unless the team turned it off on Cài đặt › AI và nguồn tư liệu) gives every scene without a photo or clip one stock photo with the same rules (tall, big enough, never one another scene shows; the group's order, skipping sources turned off, without a key or failing in that job), stored with `scenes.image_auto` until a member changes or keeps it, and with its credit when it needs one; it never makes AI photos and fails only when every source failed |
| Photos and clips from any site (pasted link or dragged photo), TikTok videos | "Dán ảnh/link", a drop from another tab, "Tìm trên Google" and "Tìm trên TikTok" (only open Google Ảnh or TikTok's video search in a tab) | `POST /scenes/{id}/media-from-url` ([remote_media.py](../api/src/reels_api/remote_media.py)) downloads the link inside the request: http(s) only, the host must resolve to public internet addresses and every connection, redirects included, is checked against the address it reached; at most 50 MB and 60 s. What arrived decides: an MP4/MOV/WebM container is a clip (then `clips.first_part` keeps its first minute and the clip upload's checks run), anything else must pass the photo upload's checks within 15 MB. A `tiktok.com` link (any subdomain) goes to yt-dlp instead, which fetches the single video's file from TikTok (largest size, H.264 before HEVC, 50 MB), refusing photo posts and lists. A photo's link is stored as `image_source`; a clip's is not kept. A copied photo or a `data:` thumbnail is uploaded by the browser through the normal photo upload. The member chooses the photo or clip and is responsible for it, as for an upload; no Google or TikTok API is used. |
| Photos and clips the topic group already uses | "Đã dùng trong nhóm" on a scene | `GET /scenes/{id}/group-media?q=` lists, from the other videos of the scene's topic group, the scenes holding a photo or clip (at most 60): with `q`, those whose keywords and text hold every typed word, accents and case ignored; without, all, ranked by the words their keywords and text share with this scene's keywords, newest first among equals. `POST /scenes/{id}/reuse` copies one into the scene as its own file (a photo keeps its `image_source`, a clip goes through the clip upload's checks); both videos stay independent. Another group's scene is refused. |
| Stock video clips (Pexels Videos, Pixabay Videos) | The picker's "Video" mode | Searched by the api ([stock_clips.py](../api/src/reels_api/stock_clips.py)) with the same keys as the photos; Pexels asked for portrait clips. Of each clip's files the one closest to 1080 px wide is offered. A chosen clip is named by its id, searched again, downloaded (at most 50 MB) and stored like an uploaded clip, so the render never fetches anything. |
| Gemini (Google AI Studio) | AI photos for scenes that have neither a photo nor a clip, in the `image` job | Called only from the worker ([imagegen.py](../api/src/reels_api/imagegen.py)), from the scene's `image_prompt` (written in English by the script, the title scene's from `title_image_prompt`; a title scene without one: its first line of text), followed by the team's shared style ([image_style.py](../api/src/reels_api/image_style.py)). The model is configurable; the default is `gemini-2.5-flash-image`, asked for a 9:16 frame. The bytes pass the upload checks before they are stored with `image_source` = `ai:<model>`, and every call is counted on the job like the script job counts Claude. A refused prompt fails only its scene; a missing key or an exhausted quota fails the job and keeps the scenes already done. | Free for commercial use; the app shows no attribution, which is why Openverse is limited to works without conditions; Wikimedia photos that need credit are flagged instead (decisions 2026-11-09-stock-wikimedia-unsplash). Pixabay API terms: download images that are used (no hotlinking) and cache search results for 24 hours (under the system temp folder). Searches inside a request give up after about 10 seconds. |
| "Sửa ảnh" (image_edit job) | A scene's photo changed by AI from its card ([image_edit.py](../api/src/reels_api/image_edit.py)). "Xóa vùng" erases the boxes a member draws (logo, watermark, stray object): `lama` runs LaMa (ONNX, `LAMA_MODEL_PATH`, baked into the worker image) on the worker's CPU, free; `cloudflare` calls Workers AI's inpainting model (`IMAGE_INPAINT_CF_MODEL`) with the team's Cloudflare token. Only a square around the boxes goes through the model, at 512×512, and is pasted back with a soft edge, so the rest of the photo keeps its sharpness. "Sửa theo mô tả" sends the photo (at most 1536 px) and the member's words to Gemini (`gemini`, paid). The result passes the upload checks; the scene keeps its `image_source`, and the photo from before the first edit stays in `scenes.image_original_key` for "Khôi phục ảnh gốc" (`POST /api/scenes/{id}/image-original`) until the scene gets another photo or a clip (a crop keeps it). Calls to Cloudflare and Gemini are counted in `image_calls`. | LaMa (Carve/LaMa-ONNX) is Apache-2.0. Erasing a stock site's watermark does not license its photo: a link from a stock site gets a warning when pasted (`remote_media.stock_site`). |
| "Tìm chữ/logo tự động" and "Làm mờ vùng" | Finding: the image_marks job runs PP-OCRv4's text detector (ONNX, `TEXT_DETECT_MODEL_PATH`, about 5 MB, Apache-2.0, in the worker image) on the scene's photo, free, and keeps boxes a little wider than the writing; a logo with no letters is not found. Blurring a clip: `POST /api/scenes/{id}/video-blur` saves boxes over the rendered frame; the renderer ([blur.py](../worker/src/reels_render/blur.py)) cuts each box out of the framed clip, blurs it with `boxblur` and lays it back before the colour grade, for the whole scene; the app's previews blur the same pixels with Pillow. A video with a blurred clip is sent to a render machine with the `clip_blur` option, so a machine on older code refuses it instead of showing the logo. The MCP server offers "Xem ảnh gốc của cảnh", "Sửa ảnh của cảnh", "Khôi phục ảnh gốc của cảnh" and "Làm mờ vùng trên video của cảnh", so a member's own Claude can find a logo by looking and draw the boxes. | PP-OCR (SWHL/RapidOCR) is Apache-2.0. |
| Cloudflare Workers AI | AI photos, the second provider of the `image` job, beside Gemini. The provider is fixed on the job when it is queued (`jobs.image_provider`): the one a member picked from the button's arrow, else the team's default ([image_providers.py](../api/src/reels_api/image_providers.py): chosen on Cài đặt › AI và nguồn tư liệu, else `IMAGE_GEN_PROVIDER`, else Cloudflare when it is set up, else Gemini). Running out of Cloudflare never switches to Gemini by itself. | Called only from the worker ([imagegen.py](../api/src/reels_api/imagegen.py)): REST `POST /accounts/{account}/ai/run/{model}` with a Bearer API token (from Cài đặt › AI và nguồn tư liệu or `IMAGE_GEN_CF_API_KEY`) and `IMAGE_GEN_CF_ACCOUNT_ID`; default model FLUX.1 schnell (`@cf/black-forest-labs/flux-1-schnell`, 4 steps). It ignores width/height and answers a 1024×1024 square, which imagegen cuts at the centre to 9:16 (JPEG) before the same upload checks; `image_source` = `ai:<model>`. The free allowance is 10,000 neurons a day (about 57 photos), reset at 00:00 UTC; running out or a bad token fails the job, a refused prompt fails only its scene. | FLUX.1 schnell is Apache-2.0; no SynthID watermark. |
| FFmpeg | Rendering | Installed in the worker image from Debian's package ([api/Dockerfile.worker](../api/Dockerfile.worker)); on the dev host installed natively (see [deployment.md](deployment.md#current-state)). |

Instagram Reels go through the Instagram Content Publishing API with the Page's own token, to the Instagram Business/Creator account linked to the Page ([instagram.py](../api/src/reels_api/instagram.py), called only from the worker): the Page check reads the account's id from `GET /{page-id}?fields=instagram_business_account` (else `connected_instagram_account`, which Meta fills for some links), then its username alone with `GET /{ig-user-id}?fields=username` (left empty when refused: the id is all posting needs), into `fanpages.instagram_user_id`/`instagram_username`; a refused read keeps the last one and says why in `fanpages.instagram_error`, shown on "Quản lý kênh" (migration 0112); the `ig_publish` job ([ig_publish.py](../api/src/reels_api/ig_publish.py)) makes a Reel container (`POST /{ig-user-id}/media`, `media_type=REELS`, `upload_type=resumable`, the caption cut to 30 hashtags and 2,200 characters), gives Instagram a `video_url` to fetch the MP4 from (`GET /api/instagram/media/{sealed-token}/video.mp4`, no sign-in: the token seals one post id, expires after 6 hours, and the route serves that post's file only while it is `pending`; the base address is `INSTAGRAM_VIDEO_BASE_URL`, else the first https origin of `ALLOWED_ORIGINS`), or, with no public address (local dev), sends the MP4 by resumable upload to the `uri` the container creation returned (`rupload.facebook.com`; used only when it is on the upload server's own host, else `INSTAGRAM_UPLOAD_URL/{container-id}`), logging the size, container and target, and showing the upload server's own `debug_info` refusal (`type: message`) as the job error, waits for `status_code` `FINISHED`, sets `finish_sent_at`, then `POST /{ig-user-id}/media_publish` and reads the media's `permalink`. A retry of a post with `finish_sent_at` looks for the Reel among the account's newest media by its caption before posting again. Instagram has no scheduled time through the API: a post set for later waits as `scheduled` and `jobs.queue_instagram_posts`, in the worker's minute round, queues its job at its time, or cancels it (with a failed job saying why) when it is over 24 hours late. Token permissions: `instagram_basic`, `instagram_content_publish`, `pages_read_engagement`. Instagram's numbers and comments are not read.

### AI service usage on Cài đặt › AI và nguồn tư liệu

`GET /api/settings/sources/usage` ([service_usage.py](../api/src/reels_api/service_usage.py)) fills a "Hạn mức" line
on the Cloudflare, Gemini and ElevenLabs cards, read apart from `/settings/sources` so the page shows at once. What each
service can tell differs:

- **ElevenLabs:** exact, from `GET /v1/user/subscription` (characters used and allowed, the tier, when they reset). A
  key limited to some permissions needs "User › Read"; without it the card says so.
- **Cloudflare:** today's neurons (UTC day) from the GraphQL Analytics API (`POST /graphql`,
  `aiInferenceAdaptiveGroups.sum.totalNeurons`), against the free 10,000; this needs the token to also have "Account
  Analytics › Read". Without it the card says so and shows the app's own count from `ai_service_calls`, which misses
  any other use of the account.
- **Gemini:** Google has no API for the quota left or the money spent, so only the app's own count of today's requests
  (photos, photo edits, narration; the day is Pacific time, as Google's daily limits) and a link to AI Studio's usage
  page.

The services' answers are kept in the process for 5 minutes per key (an error too); "Làm mới" asks again
(`?fresh=true`). Tests reach both through the fake services, like every other call.

## Data Flow

1. A member enters a topic; the API creates a draft video and a script job.
2. The worker calls the team's LLM (Claude unless another provider is chosen on `/settings/ai`) with the editable script prompt and the banned words (see
   [content.md](content.md#script-generation-contract)), and saves the script.
3. Members give every scene a photo or clip (upload, or a stock photo the api stores); "Tạo ảnh AI cho cảnh thiếu" instead runs an image job that generates the missing photos with the AI image provider and stores them the same way; "Tạo ảnh AI" on one scene's card runs the same job for that scene only (`jobs.scene_id`), replacing its photo or clip, and any failure there fails the job while the scene keeps what it had. Members then edit the script, music, and post texts; each field saves on its own.
4. "Render" enqueues a render job after the pre-render checks pass.
5. The worker renders the MP4 from the saved data into storage and records it on the video.
6. The video page plays and downloads the MP4; `/jobs` lists every job (`whose=mine`: the ones the member started).

## Data Model

Built (migrations in [api/migrations/](../api/migrations/), models in
[models.py](../api/src/reels_api/models.py)):

| Table | Key contents |
|---|---|
| `departments` | A group the director runs on /muse ([decision](decisions/2026-12-02-departments.md)). `users.department_id` (one at most) and `users.is_director` (migration 0154, set by `python -m reels_api set-director`). A member of a department owns at most 2 Pages (`departments.PAGE_LIMIT`). The director gives a member a Page of his own or one nobody owns and recalls it (`departments.hand_page`: owner changes, the old owner's Shopee, TikTok and YouTube links are cleared, the change is logged in `edit_logs` as `fanpage`; [decision](decisions/2026-12-02-director-moves-pages.md)). `departments.seats` (migration 0157, five at first) is the chairs the /muse chart draws and the most members a department takes; the overview adds the director's box, his Pages not yet given and the totals ([decision](decisions/2026-12-02-muse-org-chart.md)). A Page also moves straight from one member to another (`POST .../members/{id}/pages/{page}/move`, one log entry; [decision](decisions/2026-12-02-muse-move-page.md)). Routes: `routes_departments.py`. |
| Page map | `GET /api/departments/{id}/pages` (`departments.page_map`, [decision](decisions/2026-12-02-muse-page-map.md)): a row per Page a member owns, with its token state, group, followers, queue size and today's slots taken (`published` plus `scheduled` publications of today in Vietnam time over the Page's posting times). `muse_use` on each member's card: of their videos made in the last 30 days, how many have `assistant_app = "Muse"`. Nothing is stored for either. |
| `muse_tasks` | A job the director gives a member of a department (migration 0156, [decision](decisions/2026-12-02-muse-tasks.md)): kind (`make_videos`, `fill_footage`, `fix_video`, `custom`), body, optional count, Page and video, status (`pending`, `doing`, `done`, `cancelled`) and the result note. Deleted with its department. Routes: `routes_muse_tasks.py`; MCP: `list_my_tasks`, `update_my_task`. |
| `users`, `sessions` | Members and their login sessions (see [Web App and Auth](#web-app-and-auth)). `users.avatar_key` (migration 0158, [decision](decisions/2026-12-02-member-avatar.md)): the member's picture, a 256 px square JPEG in storage (`avatars.py`), set by the director from /muse (`POST/DELETE /api/departments/{id}/members/{user}/avatar`, `PATCH .../members/{user}` for the name) and read through `GET /api/avatars/{user}`; `avatar_url` rides on every payload that names a member. `users.assistant_avatar_key` (same migration): the picture of the director's own Muse assistant, `.../assistant-avatar`, `GET /api/avatars/{user}/assistant`. Both pictures also take a link (`.../avatar/link`, `.../assistant-avatar/link`, fetched by `remote_media.download`). `users.changelog_seen_at` (migration 0132): when the newest change they were shown in "Có gì mới" was merged (["Có gì mới"](#có-gì-mới-whats-new)). |
| `videos` | Topic, whether the script exists, how it is built (`mode`, migration 0054: `slides`, each scene over its own photo or clip, or `single`, "Video xuyên suốt", the title scene's photo or clip under every scene; switching keeps every photo, clip and layer), narration on/off, its own settings (`options`: voice, reading speed as a tempo factor, voice level, ducking, the pause after narration, transition, motion, zoom, text style, captions; empty for older videos, which render the original template, see [video_options.py](../api/src/reels_api/video_options.py)), an upload's file and facts (`source_mp4`, `media_info`, `upload_note`, `upload_key`, migration 0130, mode `upload`, see "MP4 tải lên"), title options, caption, hashtags, affiliate suggestions, pinned comment (`pinned_survey`, migration 0110: its "Dòng khảo sát", under the title and the scenes filled in when it is shown; the older template `pinned_comment` is no longer read, see [content.md](content.md)), self-review notes, music suggestions, optional MP3 with volume, the current MP4 with its length, render time and render fingerprint, the review gate (`review_status` `pending_review`, `approved` or `rejected`, `approved_by_id`, `approved_at`, `approved_via` `web`, `muse_chat`, `auto` or `legacy`, and `approved_signature`, the fingerprint of the MP4 approved; migration 0129, [review.py](../api/src/reels_api/review.py), [decision](decisions/2026-11-26-review-gate.md)), its content strategy and script by beat (`strategy`, `beats`: JSONB, null for a video made without them; migration 0131, [strategy.py](../api/src/reels_api/strategy.py), [decision](decisions/2026-11-26-strategy-beats.md)), whether a member wrote the script by hand (`hand_written`) and where it came from (`source_note`, migration 0144: the imported file's name or what an assistant gave, "" when unsaid), whether a member's own assistant wrote it through MCP (`written_via`, migration 0056: `assistant`, see [chatgpt.md](chatgpt.md)) and which one (`assistant_app`, migration 0059: ChatGPT, Claude, Claude Code, Gemini, Antigravity or Muse, "" when unknown), its "Loại nội dung" (`content_type`, migration 0058: free text up to 40 characters, "" for none), thumbnail, the clone snapshot for a cloned draft, the sample video it learned from and the way chosen (`reference_id`, `reference_mode`: quick, twostep, review, reuse), creator, "Không dùng tiêu đề" (`no_title`, `kept_title`: the title text kept aside, migration 0136) |
| `videos.sansale` (pictures) | A "Săn Sale" episode's own pictures ([sansale_photos.py](../api/src/reels_api/sansale_photos.py)): `photos` by media id (file, size, `transparent`, `source_url`, `sha256`, warnings), named by `episode.photo_media` and `features[].photo_media`. `POST /api/sansale/{id}/photos` (a file or a link fetched at once), `GET …/photos/{media_id}`. Features have an `id` their voice lines (`f:<id>`) follow, and `feature_mode` says how their scenes are drawn (migration 0164, [decision](decisions/2026-12-07-sansale-scene-photos.md)). |
| `video_events` | One step of a video's review ([review.py](../api/src/reels_api/review.py), migration 0129): `type` (`approved`, `rejected`, `restored`, `review_requested` when a render sends it back to review, `publish_skipped` when a posting job found it not approved), `from_status`, `to_status`, who (`actor_user_id`, none for the system), `channel` (`web`, `muse_chat`, `auto`, `system`) and a small `payload`. Also a YouTube claim noted by hand (`youtube_claim`, `youtube_claim_cleared`, `payload.note`; [youtube_claims.py](../api/src/reels_api/youtube_claims.py), migration 0137): the newest of the two says whether the video's YouTube row shows "Bị chặn". Deleted with the video. |
| `video_references` | A sample video members learn from ("Từ video mẫu", [reference.py](../api/src/reels_api/reference.py)): the pasted link (null for an upload), a display name (the link or file name), the stored file `references/<id>/source-….<ext>` (null until the job downloads a link), its length, its words with their seconds (ElevenLabs Speech-to-Text; empty when silent; as timed lines in `transcript` and, since migration 0055, word by word in `words` `[{text, start, end}]`), its stills `[{second, key, note}]` (up to 16, the note written by the analysis), the analysis (empty until written; members may edit it), who added it and when. Kept until a member deletes it, so more videos can learn from it and cut clips from it; deleting it removes its files, and the videos made from it keep their scripts and clips (`videos.reference_id` becomes null). |
| `knowledge_topics` | One topic group of `/knowledge`: unique name, script prompt, clone prompt, "Từ video mẫu" learn and analyse prompts (`learn_prompt`, `analyze_prompt`; empty: the defaults in `prompts/`), banned words, `photo_hint` ("Gợi ý tìm ảnh", added to both prompts for the photo keywords; empty: nothing added), `voice_id` (the group's own narration voice, migration 0062: a new video of the group starts with it over its maker's own defaults, `video_options.apply_defaults`; empty: the maker's own defaults); `voice_backup_id` ("Giọng phụ", migration 0120: the voice `jobs.narrate` reads a scene with when every key of its own voice's service is wrong or spent, possibly of another service; empty: none, the job fails as before; a busy or broken service does not use it); `voice_format` ("Giọng đọc theo vai", migration 0127, groups 6, 7 and 10 moved to VieNeu Huyền My by 0128, JSONB, `{}` for none; [voice_format.py](../api/src/reels_api/voice_format.py)): `mode` single or multi, `roles` (each `all`/`op`/`comment`/`cta` with `source` `provider` and a `voice` or, in multi, `voices` read in turn, or `source` `custom` for an MP3 uploaded per scene; optional `volume` and `note`) and `rules` (`max_gemini_scenes`, `excited_tag`); stored and shown on Kho kiến thức and in MCP `list_topic_groups`, never applied to scenes by itself (scenes have no role); `text_look` ("Chữ & phụ đề", migration 0074: the text fields of `video_options`, `text_looks.FIELDS`, over the maker's own defaults in `video_options.apply_defaults`; null: the maker's), `text_ai` ("AI chọn kiểu chữ cho từng video": the script prompt asks for a `text_look` and `jobs.save_script` puts it over the group's) and `text_suggestions` (the last `text_look` job's looks, kept for a member to pick); `video_mode` ("Kiểu video", migration 0073, `slides` by default for every group: `slides`, `single` or `alternate`, odd Vietnam calendar days `single` and even days `slides`), the mode of its new videos unless one is asked for the video, decided in one place for every way a video is made (`routes_videos.start_video` with `videos.resolve_video_mode`: the web, the team's AI, MCP); `video_look` ("Chuyển động & âm thanh", migration 0142: transition, motion, zoom, narration on or off, reading speed, voice volume, pause, ducking, music volume, and the library track (`music_track_id`, null: no music) with its start second of its new videos, over their maker's defaults; null: the maker's; a track gone or claimed leaves the maker's, [decision](decisions/2026-11-28-group-video-look.md)); its own "Mẫu dựng" (`knowledge_topic_templates`, migration 0066, saved templates it holds) and `edit_template_default` ("app" or one of them, null for none: what its new videos take over their maker's own, see Edit templates below); its 30-day plan's prompt (empty: the default), start date (day 1, Vietnam time), ideas per day for the AI (1–10), its posting times (`plan_post_times`, 1–10 "HH:MM", the n-th idea of a day suggested at the n-th, in the zone `schedule_timezone`, migration 0134: Vietnam or a US zone, [schedule_tz.py](../api/src/reels_api/schedule_tz.py)), the AI's last plan as a draft (`plan_draft`) until a member saves or drops it, and `video_target`, the number of videos its trial counts towards ("Tiến độ verdict", null: no banner); `team_edit` ("Cho cả đội sửa", migration 0071, true by default): false, only its maker (`created_by_id`) edits the group (`PATCH /api/knowledge/topics/{id}`), its plan (every write of `routes_plans`, the import preview included) and restores its history, others get 403 `group_locked` (`ownership.ensure_group_editor`); only the maker flips it, and `POST /api/knowledge/topics/{id}/owner` ("Nhận nhóm") gives a group with no maker one; `no_people` ("Không dùng cảnh có người", migration 0090, on for "Ăn Lành Sống Khỏe" only: assistants pick footage without faces or bodies, hands at work being fine; carried on every video payload); `outro_cta` ("Cảnh kết Theo dõi & Chia sẻ", migration 0115, off for every group: its new videos end on the shared outro scene, [Motion Scenes](#motion-scenes-hyperframes)); `media_folder` (migration 0076, unique, null: none), the folder of the "Kho tư liệu" its "Tư liệu" tab shows, following a rename of the folder and unlinked when the folder is deleted. Empty until written. A video points to one; it cannot be deleted while videos do. Replaced the `settings` rows, which stay unread so a rollback finds them. "Mô tả YouTube" (`youtube_meta`, migration 0126, JSONB `{hashtags, keywords, cta, disclaimer}` or null for none): what its videos' YouTube uploads carry instead of the Facebook caption ([youtube_meta.py](../api/src/reels_api/youtube_meta.py))., `qc_config` ("QC & duyệt", migration 0136, [qc_config.py](../api/src/reels_api/qc_config.py): `title_required` and the yellow ranges `total_seconds`, `scene_count`, `channel_seconds`; null is the app's defaults) |
| `topic_plan_items` | One idea of a topic group's 30-day plan ([plans.py](../api/src/reels_api/plans.py), [routes_plans.py](../api/src/reels_api/routes_plans.py)): day (1–30, or null: the group's Backlog), place in the day (or the Backlog), topic, pain group, pain, hook, the video made from it (unique; `SET NULL` when the video is deleted, and freed when its maker moves the video to another group with `PUT /api/videos/{id}/group`, which changes nothing else in the video), who changed it. At most 10 a day (300 in the Backlog) and no topic twice, checked by the api under a lock on the topic group. Its status is read from the video and its posts (Đã hẹn giờ, Đã đăng). Deleted with the group. Saving an imported or AI plan replaces the 30 days and keeps the Backlog, but for an idea the new plan puts on a day; an idea with the topic of one that had a video keeps that video. A previewed file is loaded by `POST /api/plans/{id}/apply` (`plans.apply_import`) in one of four modes: `overwrite` (the same as saving), `append` (to the end of the file's days), `next_empty` (the file's days in order into the first empty days; fewer empty days than the file has is refused with 409 `plan_not_enough_days` unless `fit`) and `replace_days` (only the file's days, refused like overwriting when they hold a teammate's idea). In every mode but `overwrite` a topic the plan already has on a day is skipped, one waiting in the Backlog moves onto its day with its video, and a day stops at its most ideas; the answer carries a `report` of the days filled, added to, replaced or emptied and of what was skipped. Loading never deletes a video. |
| `topic_docs` | A Markdown document of a topic group ("Tài liệu" on Kho kiến thức, migration 0124, [topic_docs.py](../api/src/reels_api/topic_docs.py), [routes_docs.py](../api/src/reels_api/routes_docs.py)): `section` (`job`, `template`, `plan`, `prompt`, `report`), file `name` (unique in the group, ends in `.md`), `body` (≤ 200,000 characters), `pinned`, who made and last changed it and when. Reading is open to every member; writing follows the group's "Cho cả đội sửa" (`ownership.ensure_group_editor`). The copy in the app is the master. Deleted with the group. API: `GET /api/topic-docs?topic_id=&q=&section=` (no text), `GET/PATCH/DELETE /api/topic-docs/{id}`, `POST /api/topic-docs?topic_id=`; MCP (`reels:read`): `list_docs`, `get_doc`. |
| `scenes` | Belongs to a video; the title scene or a content scene, order, seconds (and `seconds_auto`, "Tự khớp lời đọc": once the narration is made the seconds become its length plus the pauses around it, within 1–10 s; typing the seconds turns it off; on for the scenes the app writes, off for scenes from before 0034), on-screen text with `*red*` markup, voice text (and its narration: `voice_key`, `voice_signature`, `voice_seconds`; a member's uploaded MP3, `POST`/`DELETE /api/scenes/{id}/voice` or MCP `upload_scene_voice`, is signed `custom:<sha256 cut to 64>` with its file's name in `voice_name`, migration 0127: `videos.made_voice_seconds` keeps it whatever the text and voice, so voice jobs and renders never read the scene again, and `videos.render_signature` takes its signature so another file marks the MP4 outdated; only the video's maker sets or removes it), Vietnamese and English stock-search keywords, image prompt, the stored photo and where it came from (upload, `ai:<model>` for a generated one, or the stock photo's URL), the reason a photo is missing, the optional clip with its length and start time (and, migration 0055, `video_sound`, "Tiếng gốc": the clip's own sound is heard in the render, and `words`, what that sound says `[{text, start, end}]` in the clip's own seconds, set by "Edit từ footage"; a new or removed clip clears both, a split copies them; and, migration 0085, `video_loop`, "Lặp clip", cleared the
same way and part of the MP4 fingerprint only while on; a scene's `issues` in the api name each reason's field so the
page can offer its fix), the last narration MP3 with its length and the signature it was made from, and where a member dragged its text box (`text_x`, `text_y`, the box centre; null: the video's place in `videos.options.text_position`, else the template's). Whether its photo is the app's unchecked pick (`image_auto`). The photo it had before "Sửa ảnh" first changed it (`image_original_key`, migration 0057), for "Khôi phục ảnh gốc"; dropped with the file when the scene gets another photo or a clip. The writing "Tìm chữ/logo tự động" found on its photo (`image_marks`, with the photo's key, so it is offered only while that photo is shown). Its "Khung ảnh" (`image_fit`, migration 0121: null "Tự động", `cover`, `whole`, `square`) and where the square is cut (`image_crop_offset`, 0–1, null the middle; any new photo drops it), sent to the renderer as `image_fit` and `image_crop_offset` for a content scene's photo on a slide video ([framing.py](../worker/src/reels_render/framing.py)); the photo's size after its padding is taken off is measured once per api process, for the card's `image_frame`. The boxes "Làm mờ vùng" blurs on its clip (`video_blur`, with the clip's key, so another clip drops them), fractions of the 1080×1920 frame, sent to the renderer as the scene's `video_blur`. `motion` (JSONB, migration 0048): a "Cảnh động" — the HTML an assistant wrote, its seconds, a copy of the photo it may show (`photo_key`), the clip it made (`clip_key`) and `pending` while its job runs; shown only while `video_key` is still that clip. Migration 0091 (2026-11-15, the comment-reading pages): `voice_id`, the scene's own narration voice (null: the video's; `video_options.scene_voice` is the one place every narration step asks, so making, signing and checking the MP3 agree and a scene with its own voice is not read again on each render; a split copies it, a duplicate keeps it, templates do not carry it), and `reveal`, how its card shows part by part ("Hiện dần", below; null: whole). |
| `competitors`, `competitor_scans`, `competitor_videos` | "Phân tích đối thủ" (migration 0098, [Competitor Analysis](#competitor-analysis-through-the-chrome-extension)): competitors, each scanned by one member (`owner_id`) and read by the whole team ([decision](decisions/2026-11-17-competitor-team-read.md)) (canonical `fb_url` unique per member, `fb_id` of a numeric address, `kind` `page` or `profile`, name and followers read by the scan); scans (`queued`, `running`, `partial`, `done`, `failed`; `scope` with `max_videos`; `videos_found`; `heartbeat_at`, the page's last word; `error`); and the videos each scan saw (unique `fb_video_id` per scan, its reel link, views normalized and as shown, place on the grid, `type` `reel` or `video` (the Videos tab, M5); caption, sound and reactions empty until
they are read, M3; the posting time as written, `posted_raw` (migration 0099), and read, `posted_at`). `competitor_comments`: a sample of the comments of the most viewed reels (text, likes, place;
never the author). `competitor_reports`: what the assistant saved (markdown, topics, pain points,
recommendations, which assistant, and since migration 0100 whose Claude, `created_by_id`) and the scan's
numbers then (`summary`). Deleted with the member. `users.competitor_scanner_at`: when their page last claimed, so MCP says whether a queued scan will be picked up. |
| `fanpages` | A connected Facebook Page: its id and name, the Page's encrypted token and its last characters, in use or stopped, who changed it last, and the worker's last check of its token: when, its error (null when it worked), when a member asked for one, the followers it read, the Page's profile picture link (`picture_url`, migration 0075, `picture.type(large){url}` of the same read; Facebook's links expire, so every check brings a fresh one and a check without one keeps the last; https links only), and what went wrong reading its Page Insights (`insights_error`); the one topic group it posts (`knowledge_topic_id`, `SET NULL` when the group is deleted) and its own posting times (`post_times`, "HH:MM" in `schedule_timezone`, migration 0134, null meaning Vietnam; `post_times` null: the group's times in the group's zone); the YouTube channel its videos' "Tải lên YouTube" opens with (`youtube_channel_id`, migration 0097, one its owner connected, `PUT /api/fanpages/{id}/youtube-channel`). ("Bán tự động", migration 0064, went with migration 0079: decisions 2026-11-12.) |
| `brands` | A "Kênh" ([brands.py](../api/src/reels_api/brands.py), migration 0082): a unique name and slug, its one logo (`logo_path` the upload, `logo_badge_path` the round badge made from it, `logo_version` a 6-character content hash used as the badge's `?v=` and in the MP4's fingerprint), the one Page it owns (`fanpage_id`, unique, `SET NULL`), its TikTok (`tiktok_username`, `tiktok_account_id`) and YouTube (`youtube_channel_id`, `youtube_handle`) identifiers kept to filter where a video may be posted, `logo_default_on` and its owner. A video holds `brand_id` and `logo_enabled` in `options`; a new video starts on its maker's channel (`brands.default_for`: their own brand with a logo whose active Page is in the video's topic group; none otherwise, so a logo stays on its own Page's videos, see [2026-11-20-brand-default](decisions/2026-11-20-brand-default.md)), its switch left to `logo_default_on`; with the logo on, the render lays the badge over the joined scenes, on the content scenes only (its ring 130 px at x 750, y 660 unless the video's `logo_position` / `logo_size` say otherwise; the title scene has none) and `/api/videos/{id}/publish` refuses any Page but the brand's (409 `brand_mismatch`). API: `/api/brands` (list, create, get, patch, delete; delete 409 while a video uses it), `POST|DELETE /api/brands/{id}/logo`, `POST /api/brands/{id}/logo/from-fanpage`, `GET /api/brands/{id}/logo/badge.png?v=`. Decision: [2026-11-13-brand-logo](decisions/2026-11-13-brand-logo.md). Its logo on articles' photos (migration 0092, [photo_logo.py](../api/src/reels_api/photo_logo.py)): a white logo for dark photos (`logo_alt_path`, `logo_alt_version`), the place (`photo_logo_position`, one of nine, `bottom_right` by default), width and distance from the edges in % of the photo's short side (`photo_logo_size` 12, `photo_logo_margin` 3), its shape (`photo_logo_shape`: `circle` by default, `rounded` or `none`; a badge is square, at least 120 px, at least 16 px from the edge, with a ring `photo_logo_border` / `photo_logo_border_color`, `#FFFFFF`, 6 % of its diameter and at least 4 px, and a soft `photo_logo_shadow`; migration 0095), `photo_logo_opacity` (1) and `photo_logo_alt_threshold` (the brightness, 0–1, under the logo below which the white logo is used; null: never). The uploaded logo itself is laid on, cover-fitted into the shape on the ring's colour (so a transparent PNG is solid all through) and never stretched; `none` lays it as uploaded, its transparency kept, and only then is the white logo for dark photos used. API: these fields in `PATCH /api/brands/{id}` (400/422 outside 3–40 %, 0–20 %, 10–100 %), `POST|DELETE|GET /api/brands/{id}/logo-alt`, `GET /api/brands/{id}/photo-sample?ratio=1:1|4:5|1.91:1` (a sample photo with the logo, the settings being dragged passed in the query). Decision: [2026-11-15-article-photos-and-logo](decisions/2026-11-15-article-photos-and-logo.md). |
| `articles` | An article ("Bài viết", [articles.py](../api/src/reels_api/articles.py), [routes_articles.py](../api/src/reels_api/routes_articles.py); `POST /api/articles/from-product` drafts one of kind `san_pham`, migration 0147, from an affiliate product of the member's: [product_content.py](../api/src/reels_api/product_content.py), [decision](decisions/2026-11-30-content-from-products.md)): a photo or text post for a Page, named "article" in code because "post" already means a `publications` row. Its topic group (`SET NULL` when the group goes), kind (`kien_thuc`, `meo`, `cau_hoi`, `canh_bao`, `tra_loi_binh_luan`, `checklist`), topic, caption, up to 5 hashtags, the photo search words (`image_query`, "Từ khóa tìm ảnh"), the AI photo's prompt (`image_prompt`, "Nâng cao: Prompt ảnh AI"; empty: the search words, then the topic, then the caption's first line) and shape (`image_aspect`: `1:1`, `4:5` by default, `1.91:1`), the visitor's comment a `tra_loi_binh_luan` article answers, who made it and when. Its photos are `article_images` rows; none is a text post. Its status is read from its `publications`: a draft, being posted, failed, scheduled, published. Like a video, it has a pinned comment (what its posts' comment opens with, before the products' links) and product ideas with their Shopee search (`affiliates`, `suggest_requested_at`, `suggest_by_id`, `suggested_at`, `suggest_error`). |
| `page_queue_items` | A rendered video waiting in a Page's posting queue ([page_queue.py](../api/src/reels_api/page_queue.py), [routes_queue.py](../api/src/reels_api/routes_queue.py)): the Page, the video (unique: one queue at a time; deleted with the video or the Page), its place, whether its post writes the affiliate comment, who added it and when, and when the worker last tried it and why it could not schedule it then (`tried_at`, `error`). The row is deleted once its post is made. |
| `fanpage_followers` | A Page's followers on one day in Vietnam time, the last number read that day; one row per Page and day. |
| `instagram_insights` | A Page's linked Instagram account for one day (Vietnam time), migration 0119: views, reach, interactions (likes, comments, shares, saves) and follows, each null when Instagram gave none; the last 7 days are rewritten at each Page check. `fanpages.instagram_insights_error` says why the last read failed (a token without `instagram_manage_insights`), `fanpages.instagram_followers_count` the account's followers then, `fanpages.instagram_audience` (JSONB, shares in percent by `gender`, `age`, `city` from `follower_demographics`, one call per breakdown) and `instagram_audience_error` (Instagram gives the audience only from 100 followers). An Instagram Reel the app posted is read like the other platforms' posts (`metrics.measure_instagram`, `readable()` takes `platform = instagram` with an `external_id`, a `fanpage_id` and status `published`): `instagram.media_insights` asks `GET /{media-id}/insights` for `views`, `reach`, `likes`, `comments`, `shares`, `saved`, `total_interactions` and `ig_reels_avg_watch_time` in one call (after a (#100) each alone), and the reading is a `post_metric_snapshots` row with the common numbers and `raw.numbers` for the Instagram ones. [instagram.py](../api/src/reels_api/instagram.py) `account_insights` asks `GET /{ig-user-id}/insights` a day at a time with `metric_type=total_value` for `views`, `reach` and `total_interactions`, and `follower_count` per day; a refused permission stops at the first call, another refusal loses only that metric. |
| `fanpage_insights` | A Page's views, reach and engagements for one day from Page Insights (Facebook's day), each null when not given; the last 7 days are rewritten at each check. |
| `page_comments` | A visitor's top-level comment under a reel the app posted: Facebook's id, author name, text, time, whether the Page answered it or it is hidden, offered to an article that answers it ("Trả lời bình luận"). The app's reply is `reply_id`, `reply_text`, `reply_sent_at`, `replied_by` and `handled_by_id`, `error` why the latest one failed, `dismissed_at` when it was closed because Facebook no longer has it. The hide columns and `reply_requested_at` are from the "Bình luận" page, gone on 2026-11-10. |
| `comment_reply_log` | One call to reply to a comment, refused ones too: when, the Page, the comment id asked for, the member and their assistant, the words, the result code, whether Facebook was asked and its error code. Never a token. The reply limits are counted from it. |
| `publications` | One post of a video's MP4 to a platform, whatever platform the video was made for (`facebook`, `youtube` or `instagram` for a post made by hand there and recorded with its link, `post_url`, through [routes_manual_posts.py](../api/src/reels_api/routes_manual_posts.py), or `tiktok` for a post made by hand in TikTok's app and recorded with its link, `post_url`, and the member's TikTok account, `affiliate_account_id`, or one sent through TikTok's Content Posting API: `publish_mode` `draft` or `direct`, a direct post's `privacy_level`, TikTok's `publish_id` as `remote_id` and the link added afterwards by its sender; the Facebook readings keep to `platform = 'facebook'`, so none touches a TikTok post); a video posted again has one row per post, at most one of them pending: the Fanpage, pending, scheduled, published, cancelled (never public) or deleted (taken off the platform after going public), the scheduled time, the platform's id of the post and the MP4 sent, who started it, who cancelled or deleted it and when (nobody when a check found it so on Facebook), when Facebook was last checked (`checked_at`), and when its numbers were last read (`metrics_tried_at`), what went wrong then (`metrics_error`) and when a member pressed "Cập nhật view" (`metrics_requested_at`); whether the worker writes the affiliate comment by itself (`auto_comment`, false for posts made before it), the comment's Facebook id and text, when it was last tried (`comment_sent_at`) and written (`commented_at`), what went wrong (`comment_error`), and when a member pressed "Bình luận ngay" (`comment_requested_at`); when its visitors' comments were last read (`comments_read_at`) and what went wrong then (`comments_error`); where each scene starts and ends in the MP4 it sent (`scene_marks`, `{label, start, end}` in seconds, taken by the publish job when it uploads; null for posts made before). A post of an article ("Bài viết") has `article_id` instead of `video_id` (exactly one is set) and keeps the text it sent (`post_text`), so a retry after a lost answer finds that post on the Page; one pending post per article and platform. An article's pending post that failed for a passing reason (no answer, a 5xx, the rate limit, Facebook maybe still posting) is tried again by itself (migration 0093, `article_posts.plan_retry`): `auto_retries` counts the tries planned since a member last pressed "Đăng" or "Thử lại" (which reset it), `retry_at` is when the worker's minute round (`article_posts.queue_retries`, beside the post checks) queues the next `publish` job, 1, 5 then 15 minutes after each failure, as the post's author and a retry of the failed job; the article shows "Chờ thử lại" meanwhile and "Đăng lỗi" once none is planned, which `GET /api/articles/attention` counts for its maker (the menu's badge). Decision: [2026-11-15-article-posting-retries](decisions/2026-11-15-article-posting-retries.md). Code that reads every post's video keeps to `video_id IS NOT NULL` ("Bài đăng", a Page's dashboard, the reels' medians). Since migration 0087: `source` (`app_api` sent by the app, `manual_link` recorded with its link, `meta_suite` later), `external_id` (the platform's id of the post, unique per platform; a Facebook post is also matched by `remote_id`), `channel_id` (a YouTube post's channel), `mp4_downloaded_at` and `published_at_source` (`api` or `user`); and the status `pending_link`: "Tải MP4" for TikTok or YouTube on "Bài đăng", at most one per video and platform, filled in when its link is pasted, never counted as out (the video page, TikTok's gates and Affiliate leave it out). Since migration 0111, an Instagram post sent through its Page (`ig_publish`): `fanpage_id` the Page, `post_text` the caption as sent, `remote_id` the container, `finish_sent_at`, then `external_id` the media and `post_url` its permalink; `scheduled` with `scheduled_at` while it waits for its time (the Facebook-only code: readings, comments, checks, take-down, keeps to `platform = 'facebook'`). Since migration 0097, a YouTube post sent through the member's own connection (`youtube_publish`): its title in `caption` and description in `post_text` as sent (the description is built when the upload session is opened, from the caption as it is then and the group's `youtube_meta`, and written back to `post_text` then; the value written when the post is made is only a placeholder), `upload_url` (the resumable session, saved before the file is sent and cleared once done), whose body carries the group's YouTube hashtags and keywords, or the video's own hashtags when the group has none, as `snippet.tags` ([decision](decisions/2026-11-25-youtube-description.md)), then the status `private` (uploaded, waiting for its member to make it public in YouTube Studio; `scheduled_at` is the time they planned, a reminder only), with YouTube's id as `external_id` and its Shorts link as `post_url`; the YouTube readings mark it `published` once it is public. |
| `channels` | A YouTube channel posts are recorded on (migration 0087, [routes_channels.py](../api/src/reels_api/routes_channels.py)): platform, handle (`@…`, or the channel id), YouTube's channel id when known, name, link, who added it; unique by platform and lower-cased handle. TikTok channels are TikTok `affiliate_accounts` (added from their link on "Quản lý kênh" too) and Facebook ones `fanpages`. |
| `post_metric_snapshots` | Every reading of a post's numbers (migration 0087): when, hours since it went live, views, likes, comments, shares and where it came from (`raw`). The worker's Facebook readings add one each; the `post_metrics` rows kept before were copied in. The board's 24h/7d marks and trend will read these (part 2). |
| `post_metrics` | A post's views, shares, comments and reactions on Facebook, its plays without replays, replays, reach, average and total watch time (ms), follows it brought, and its retention curve (`retention`, the share of plays still watching at evenly spaced points, from 1), each null when Facebook does not give it, with when they were read: one `latest` row, rewritten by every reading, and at most one `48h` row, never rewritten. An article's post has no views: its `reach` (Post Insights' `post_total_media_view_unique`), shares, comments and reactions are kept, the rest null. |
| `jobs` | Belongs to a video; kind (script, clone, learn: a script from a sample video, render, publish, unpublish: takes the post `publication_id` off Facebook; check: reads that post on Facebook and records what it says; image, photos: the "Tự tìm ảnh" queued after a script or clone; voice: "Tạo giọng thật" in the preview, the narration a render would make and nothing else; an image job may name one scene, `scene_id`, and its provider, `image_provider`), status (queued, running, done, failed, cancelled), who started it, timings, Vietnamese error plus technical detail, number of LLM calls (`claude_calls`, named for the first provider) and of Gemini image calls, the provider and model a script or clone job wrote with, the job it retries. At most one queued or running job per video. |
| `article_plans` | A Page's 30-day plan of article scripts ("Kế hoạch 30 ngày" on Bài viết, [article_plans.py](../api/src/reels_api/article_plans.py), [routes_article_plans.py](../api/src/reels_api/routes_article_plans.py), migration 0094): one per Page (`fanpage_id` unique, `CASCADE`), day 1 (`start_date`, Vietnam time), `per_day` (1–10) and `post_times` (one "HH:MM" per slot, ascending), and what "Tạo bằng AI" writes from: `topic_group_ids`, `kind_mix` (article kind → %, summing to 100 or empty) and `tone`. Read by everyone, changed by the Page's owner only. API under `/api/article-plans`: `GET /pages`, `GET /{fanpage_id}` (settings, counts, the 30 days' slots, the Backlog, `next_slot_id`), `PUT /{fanpage_id}/settings` (made on the first save; fewer posts a day moves the dropped slots to the Backlog), `POST /{fanpage_id}/slots`, `PATCH /slots/{id}` (fields, `skipped`, and `day`/`slot`: a move, swapping with the script there, or both null for the Backlog), `POST /{fanpage_id}/slots/delete` (keeps scripts with an article), `POST /{fanpage_id}/import` (a CSV or JSON file, at most 2 MB and 1,000 rows, previewed with each row's errors and warnings and where it goes for `placement` `by_day_slot`/`fill_empty` and `conflict` `to_backlog`/`overwrite`/`skip`; nothing written), `POST /{fanpage_id}/import/apply` (the previewed rows, checked again, those without errors written), `GET /import-template?format=csv|json`. Decision: [2026-11-15-article-plan](decisions/2026-11-15-article-plan.md). |
| `buildpc_configs`, `buildpc_slots` | A "Cấu hình" of the Build PC series: one PC (name, platform, purpose, budget, the group whose Shopee stock it is chosen from) and its eight parts in the handbook's order, each with its planned amount, the product (a stock one, or a typed one: `manual_name`, `manual_price`, `manual_url`, migration 0165), the reference price and the episode (video) made from it ([buildpc_config.py](../api/src/reels_api/buildpc_config.py), [routes_buildpc_configs.py](../api/src/reels_api/routes_buildpc_configs.py), [decision](decisions/2026-12-04-buildpc-config.md)). |
| `article_plan_slots` | One script of an article plan: `day` and `slot` (both null: the Backlog, at most 300; unique per plan otherwise), hook (≤150), body (≤2,000), call to comment, hashtags, `image_brief`, `image_urls`, `kind` (an article kind), `knowledge_topic_id`, `keywords`, `source` (`ai`, `import`, `manual`), `skipped` ("Bỏ qua") and `article_id` (unique, `SET NULL`): `POST /api/articles` with `plan_slot_id` makes the article from it (caption = hook, body, call to comment; its kind, group, hashtags; the brief as its photo words and AI prompt), by the Page's owner; the article's payload carries `plan_slot` (day, slot, Page, the slot's time), which "Đăng" starts from. Its status is read: Chưa dùng, Đã tạo bài, Đã hẹn giờ, Đã đăng (from the article's posts), Bỏ qua. **Bình luận ghim** (migration 0103, [slot_comments.py](../api/src/reels_api/slot_comments.py), decision [2026-11-18-pinned-comments](decisions/2026-11-18-pinned-comments.md)): `pinned_comments` (up to 5 of `{type, text}`, 20–1,000 characters, in posting order), `pin_index`, `comments_source` (`import`, `ai`, `manual`), `comments_edited` (set by a hand edit; a bulk run skips it) and `comments_updated_at`. Import reads `pinned_comments`/`pin_index` (JSON) or `cmt_1..cmt_5`, `cmt_types`, `pin_index` (CSV) and previews a `Bình luận` count and an `action` (`add`, `skip_used`, `skip_posted`: a row for a slot with an article is skipped). API: `PUT /api/article-plans/slots/{id}/comments`, `POST /slots/{id}/comments/generate` (`index` for one), `POST /{fanpage_id}/comments/bulk` (`scope` `missing`/`selected`/`unposted`, `overwrite`), `GET /{fanpage_id}/comments/count`; `article_plans.audience` ("Nhóm đối tượng") feeds the AI prompt. A `slot_comments` job (`jobs.plan_slot_id`, `jobs.params`) writes them. |
| `post_comments` | The pinned comments of a script as written under one post (`publication_id` `CASCADE`, `script_id` `SET NULL`, `order` 0–4, a copy of `text`, `is_pinned`, `fb_comment_id`, `status` `pending`/`posted`/`pinned`/`need_manual_pin`/`failed`/`skipped`, `error`, `attempts`, `due_at`, `posted_at`). Made by the worker once the post is live and `articles.post_comments_enabled` ("Đăng kèm bình luận", default on) is set; the pinned one is written first, 30–60 s after, the others 20–40 s apart; retried after 1, 3, 10 minutes; a comment with a `fb_comment_id` is never written again. The Graph API cannot pin: the pinned one waits for "Đã ghim" (`POST /api/articles/posts/{id}/pinned-comments/pinned`); `.../pinned-comments/retry` is "Đăng lại bình luận lỗi". |
| `article_images` | An article's photos, 0–10 in `position` order ([article_images.py](../api/src/reels_api/article_images.py), migration 0092, which moved each article's one picture here with its logo off): the stored file (`image_key`, the photo as chosen, never changed), `source` (`upload`, `link`, `stock`, `library`, `ai`, `text_card`, `composite`), `opts` (a composite only: its lines, tag, preset, mode, focus and `source_key`, the kept copy of the dish photo, migration 0125), `source_ref` (the link or stock photo's address, `ai:<model>`, a library item's link) and `credit` (the line a stock licence asks for), `logo_enabled` (on by default) and `logo_position` (its own place; null: the brand's). Taken with the scene's tools under `/api/articles/{id}`: `POST images` (upload), `images/from-url`, `images/library` (a copy of a "Kho tư liệu" photo), `GET stock` and `POST images/stock` (the scene's stock search and its "must be a result" check, in the order of the article's group), `images/text-card`, `images/composite` ("Ảnh ghép chữ + ảnh", see below), `images/ai` (an `article_image` job); `PATCH images/{id}` (logo switch and place), `PUT images/order`, `DELETE images/{id}`; `GET images/{id}` (the file), `GET images/{id}/preview?fanpage_id=` (at most 800 px, with that Page's logo as it will be posted) and `GET image` (the first photo, the list's thumbnail). A 409 `article_images_full` past 10. **"Ảnh ghép chữ + ảnh"** ([article_composite.py](../api/src/reels_api/article_composite.py), [decision](decisions/2026-11-25-article-composite.md)): one 1080×1350 JPEG, a 450 px band of text (gradient preset `cam` or `xanh_la`, an optional series pill, 1–3 lines auto-fitted to 74% of the band and 86% of the width) over the dish photo (`cover`, or `blur`: the whole photo on a dimmed blur; `auto` picks by the photo's shape and size). `POST images/composite` (the dish photo is exactly one of `image_id`, `media_id`, `url`; `lines`, `tag` default from the caption's first line and the plan day; `replace` drops the old text cards, composites and the source photo and puts the composite first) answers with `composite_result` (`image_id`, `mode_used`, `font_size`, `warnings`: `FONT_TOO_SMALL`, `LOW_RES_SOURCE`, `UPSCALED`, `EXTRA_IMAGES`); `PUT images/{id}/composite` draws it again from its kept photo; `POST images/composite/preview` draws without saving; `GET images/{id}/composite-source`. A title that does not fit three lines is a 422 `title_too_long`; the text is never cut. The render is deterministic. MCP: `add_article_composite`. **The logo is laid on when posting**: the publish job draws each photo, at most 2048 px on its long side, with the logo of the brand of the Page posted to (none when the Page has no logo or the photo's switch is off) and posts one photo through `/{page}/photos` as before, or several as unpublished photos (`temporary` when scheduled) attached to one `/{page}/feed` post. |
| `jobs` | Belongs to a video, except a `plan` job ("Tạo bằng AI" on `/knowledge`), which belongs to a topic group (`knowledge_topic_id`, one queued or running per group) and writes the group's plan draft, a `text_look` job ("AI gợi ý" on a group's "Chữ & phụ đề", `POST /api/knowledge/topics/{id}/text-suggestions`, one queued or running per group, one LLM call asked again once), which writes the group's `text_suggestions`, and an article's jobs, which belong to the article (`article_id`, one queued or running per article): `article_caption` ("AI viết", replaces its caption and hashtags), `article_image` ("Tạo ảnh AI" of its photos: one photo from `image_provider` in its `image_aspect`, counted in `image_calls`, added last), and `publish`, `unpublish` and `check` for its posts, as for a video's; kind (script, clone, learn: a script from a sample video, render, publish, unpublish: takes the post `publication_id` off Facebook; check: reads that post on Facebook and records what it says; image, photos: the "Tự tìm ảnh" queued after a script or clone; voice: "Tạo giọng thật" in the preview, the narration a render would make and nothing else; motion: renders one scene's "Cảnh động" into its clip, [motion.py](../api/src/reels_api/motion.py); image_edit: "Sửa ảnh" on one scene, [image_edit.py](../api/src/reels_api/image_edit.py), with its engine in `image_provider` (`lama`, `cloudflare` or `gemini`), the boxes drawn in `edit_boxes` and the words in `edit_prompt`; image_marks: "Tìm chữ/logo tự động" on one scene's photo, which stores the boxes found in `scenes.image_marks`; tiktok_publish: sends the TikTok post `publication_id` through TikTok's Content Posting API with its sender's connection, [tiktok_publish.py](../api/src/reels_api/tiktok_publish.py); youtube_publish: uploads the YouTube post `publication_id` private through YouTube's resumable upload with its sender's connection, [youtube_publish.py](../api/src/reels_api/youtube_publish.py); ig_publish: posts the Instagram post `publication_id` to its Page's linked account, [ig_publish.py](../api/src/reels_api/ig_publish.py); an image or motion job names one scene, `scene_id`, and its provider, `image_provider`), status (queued, running, done, failed, cancelled), who started it, timings, Vietnamese error plus technical detail, number of LLM calls (`claude_calls`, named for the first provider) and of Gemini image calls, the provider and model a script or clone job wrote with, the job it retries. At most one queued or running job per video. |
| `settings` | The prompts and banned words before `knowledge_topics`; no longer read. |
| `edit_logs` | Edit history ("Lịch sử", migration 0069, [edit_log.py](../api/src/reels_api/edit_log.py)): one row per create, edit, delete or restore of a thing the team edits, by `entity_type` and `entity_id` with no foreign key (a deleted thing's history stays), `action`, `label` (its name then), `changes` (`{field: {"old", "new"}}`, whole values so any version can be put back), `source` (`web`, or `mcp` for an edit made by an MCP tool, `edit_log.SOURCE`), `restored_from_id` and the member (`SET NULL` if removed). Kept with no end date. Logged so far: videos (`video`, migration 0136's work: every field of `PATCH /api/videos/{id}` and `PATCH /api/scenes/{id}`, a scene's as `scene:<id>:<field>`, with `source` `mcp` when an MCP tool made it; see Review gate); topic groups (`knowledge_topic`): made, renamed, deleted, and every field members edit on Kho kiến thức and its plan settings; the team's shared settings, card by card ([settings_log.py](../api/src/reels_api/settings_log.py)): `settings_ai` (1: the provider in use and each provider's base URL, model and key; 2: VieNeu's key; 3: Google Cloud Text-to-Speech's key and "Chỉ dùng mức miễn phí") and `settings_sources` (1: the stock sources on or off, their keys and "Tự tìm ảnh"; 2: the AI image provider, its style and the Gemini, Cloudflare and ElevenLabs keys), a key only as "…" and its last four characters or null, never its value; `render_settings` (1: render machines on or off, machines added and removed, never a token); and `edit_template` (a saved template made, renamed or deleted). An edit that changes nothing is not logged. `GET /api/edit-logs?entity_type=&entity_id=&field=` lists them newest first; `POST /api/edit-logs/restore` (`field`, `log_id` or none for the app's default prompt, `side` "new"/"old") puts a prompt, the banned words, the photo hint or the voice back, as a new "restore" entry. The knowledge payload carries each group's `last_edit`; `GET /api/edit-logs/latest?entity_type=` gives each thing's (or settings card's) latest entry by id, the "Sửa lần cuối" lines of Cấu hình. |
| `llm_providers` | One row per provider set up on `/settings/ai` (the list itself is fixed in [llm.py](../api/src/reels_api/llm.py)): base URL and model (empty means the provider's default), the API key encrypted like a Fanpage token ([crypto.py](../api/src/reels_api/crypto.py)) and its last characters, who changed it last. |
| `user_video_defaults` | A member's own "Thiết lập mặc định" (migration 0060): every setting their new videos start with; no row means the app's built-in defaults (`video_options.VIDEO_FIELDS | DEFAULTS`, [video_options.py](../api/src/reels_api/video_options.py) `member_defaults`). There is no team level any more: migration 0067 gave every member without a row a copy of the team's (`app_settings.video_defaults`), which is left in place but never read. |
| `user_last_choices` | A member's last picked Page and topic group (migration 0061, `/api/me/last-choices`): the create, publish and queue forms start on them; a removed Page or group leaves the choice empty. |
| `api_keys` | The team's backup narration keys (migration 0107): `service` (elevenlabs, gemini, vieneu, google_tts), `label`, `key_encrypted` (crypto), `tail` (last four characters, empty for a key under 12), `position` (order tried), and `error` / `error_at`: why and when a narration last could not use the key (wrong, not allowed or out of quota), cleared once it reads again. The main key stays in `app_settings.source_keys` and its last error in `app_settings.source_key_errors` (`{service: {"main"|"env": {error, at}}}`, cleared when a new main key is saved). The api answers only names, tails and errors ([routes_api_keys.py](../api/src/reels_api/routes_api_keys.py)). |
| `ai_service_calls` | One row per request the app sends to Gemini or Cloudflare Workers AI (migration 0106): `service`, `kind` (image, edit, voice), `created_at`. Written by the image, image-edit, article-image and voice jobs before the request is sent; rows older than 35 days go as new ones come. Read only for the usage lines on Cài đặt › AI và nguồn tư liệu. |
| `app_settings` | Team-wide settings from the Cài đặt pages by key: `llm_provider` (the provider that writes scripts; Claude when unset), `video_defaults` (the team's defaults from before 2026-11-09, unread since migration 0067 copied them to the members without their own; what a member's defaults hold is in `user_video_defaults`, the music being `music_track_id`, a library track copied into each new video when it is created, skipped when the track is gone), `stock_sources_off` (stock sources the team turned off), `google_tts_free_only` (false once the team turns "Chỉ dùng mức miễn phí" off) and `google_tts_usage` (`{"month": "YYYY-MM", "chars": {kind: n}}`, the characters Google Text-to-Speech read this month, updated under a row lock). |
| `media_items` | The team's "Kho tư liệu" ([routes_media.py](../api/src/reels_api/routes_media.py), migration 0050): `kind` photo or clip, the stored file, its name, the `folder` it was dragged in with, picked or moved to ("Nồi chiên 5L/cảnh quay"; moving never changes the id), its `tags` (JSONB list, migration 0077, GIN index; lowercase without accents, "xoay-co"), the link it was downloaded from (`source_url`), a clip's seconds, who added it and when. Using one in a scene copies the file into the video, like "Đã dùng trong nhóm", so deleting it never changes a video. |
| `music_tracks` | The team music library: name, topics (names of Kho kiến thức groups or "chung", [music_topics.py](../api/src/reels_api/music_topics.py): renaming a group renames it on the tracks, deleting one takes it off them, a track left with none becomes "chung"; tags from the old fixed list stay until edited off) and one mood (a fixed list in [routes_music.py](../api/src/reels_api/routes_music.py)), source/license note, the stored MP3, who added it. Choosing a track for a video copies the file into the video's folder, so editing or deleting the track never changes a video or its render. `claimed_on_youtube`, `claimed_at`, `claimed_note` (migration 0137): "Đã bị claim trên YouTube"; such a track is refused by "Chọn từ thư viện" (web and MCP `set_audio`) and as default music, and a new video whose maker's default is claimed starts silent ([music_claims.py](../api/src/reels_api/music_claims.py)). Videos that already hold a copy are not changed: a video stores only the music's name, not its track. |
| `affiliate_products` | The team's products, typed in from the affiliate dashboard or found through Shopee's API (one row per Shopee item, member and topic group, unique since migration 0116; each member's row holds their own link and commission, so a teammate's import or pasted link never matches, updates or skips another member's row; decision [2026-11-20-affiliate-product-per-member](decisions/2026-11-20-affiliate-product-per-member.md)): platform (`shopee` or `tiktok_shop`), topic group, name, the link a member pasted (none for API products: each Page gets its own), the product page and image, Shopee's item id, shop, shop type (`unknown`, "Chưa rõ loại shop", when nobody said: decision [2026-11-30-product-data-cleanup](decisions/2026-11-30-product-data-cleanup.md)), rating, sales, price, commission rate (the total), the shop's "Xtra" part of it (`xtra_rate`, migration 0145, null when nobody said; it only changes the estimate, `affiliate.expected_commission`: Shopee's own part up to 40,000đ an order plus the whole Xtra, decision [2026-11-30-shopee-commission-cap](decisions/2026-11-30-shopee-commission-cap.md)) and when the commission ends, when the price or a rate was last written or confirmed by Shopee (`commission_updated_at`, migration 0148, stamped by a model event; decision [2026-11-30-commission-figures-age](decisions/2026-11-30-commission-figures-age.md)), draft or approved, who approved it and when, creator, when the daily check last read it, and whether the worker is to read it from Shopee
(`lookup_requested_at`, `lookup_by_id`) or could not (`lookup_error`). Approval follows the platform's rules in [affiliate.py](../api/src/reels_api/affiliate.py) (Shopee: any shop type since 2026-11-05, at least 4.7 stars and 100 sales when filled in (0 = not filled in, does not block), no banned word, a commission not expired); changing an approved row sends it back to draft. A topic group with products cannot be deleted. |
| `tiktok_connections` | A member's TikTok account connected through TikTok's Login Kit ([tiktok_connections.py](../api/src/reels_api/tiktok_connections.py)): owner, the TikTok `AffiliateAccount` (one connection each), TikTok's `open_id` (one member each), username, display name, avatar, both tokens encrypted like a Fanpage token and their ends, the scopes granted, and `last_error` when a refresh was refused (the member connects again). TikTok replaces the refresh token on every refresh, so both tokens are saved over the old ones each time; a token ending within 5 minutes is refreshed before use. No token, nor any part of one, leaves the server. `tiktok_oauth_states` keeps the hash of each "Kết nối TikTok" state, its member and its 10-minute end, used once. |
| `youtube_connections` | A member's YouTube channel connected through Google's OAuth ([youtube_connections.py](../api/src/reels_api/youtube_connections.py), migration 0097): owner, the `channels` row (one connection each, `CASCADE`), YouTube's channel id (one member each), its title, both tokens encrypted like a Fanpage token, the access token's end, the scopes, and `last_error` when a refresh was refused (the member connects again). Google keeps the refresh token across refreshes; an access token ending within 5 minutes is refreshed before use. No token leaves the server. `youtube_oauth_states` keeps the hash of each "Kết nối YouTube" state, its member and its 10-minute end, used once. API: `GET /api/youtube/oauth/start`, `GET /api/youtube/oauth/callback` (back to `/settings/affiliate-accounts?youtube=connected|error`), `GET /api/youtube/connections` (the member's own), `DELETE /api/youtube/connections/{id}`, `POST /api/youtube/videos/{id}/upload` (`channel_id`, `title`, `planned_at`). A channel with a connection is not removed until it is disconnected (409). Decision: [2026-11-17-youtube-private-upload](decisions/2026-11-17-youtube-private-upload.md). |
| `affiliate_accounts` | A member's own account: platform (`shopee` with the Open API's App ID and Secret, encrypted with its last characters kept, or `tiktok` with the profile link), name, owner, in use, when the worker last read its orders and what went wrong. Only its owner reads or changes it ([routes_affiliate_accounts.py](../api/src/reels_api/routes_affiliate_accounts.py)); one with posts or orders is only stopped. |
| `affiliate_links` | A Shopee short link made with a Page's account for one product, video and Page (sub ids `v<video>`, `p<page>`); made once, when the comment is first written, and reused. An article's link has `article_id` instead of `video_id` (sub ids `bv<article>`, `p<page>`), one partial unique index for each. |
| `affiliate_suggestions` | Shopee's products for one of a video's product ideas, best first; replaced by each search, except the rows a member pasted on the video (keyword "Link đã dán", `affiliate_rounds.PASTED`). An article's suggestions have `article_id` instead of `video_id` (exactly one is set). |
| `sheet_connections` | A member's Google Sheet of products (migration 0146, one per member, a sheet one member's): spreadsheet id, tab, the group new products go into, when a reading was asked, begun and ended, the last one that worked, its error and what it did. The worker reads it with the team's service account ([google_sheets.py](../api/src/reels_api/google_sheets.py), read only) when asked and every 30 minutes ([sheet_sync.py](../api/src/reels_api/sheet_sync.py)): the "Shop" cell is split into name, type and a remark that joins `note` (`sheet_sync.split_shop`); rows match the owner's products by `sub_id2` (migration 0146 also adds `sub_id1`, `note`, `hook`, `benefits`, `pending_link` to `affiliate_products`), new ones are drafts, and a changed affiliate link waits in `pending_link` for the owner ([decision](decisions/2026-11-30-sheet-sync.md)). |
| `affiliate_conversions` | One item of an order Shopee credited to an account: Shopee's order and item, the video and Page its sub ids named, when, the item, the commission (VND) and Shopee's status; rewritten by each reading. |
| `video_presence` | Who has a video open: one row per open video page (`tab`, a random id the page picks), the member, whether that page is in "Chỉnh sửa", and when it last reported. Rows silent for 30 s are deleted at the next report ([routes_presence.py](../api/src/reels_api/routes_presence.py)); deleted with the video or the user. |
| `aff_comment_sets` | A Page's "Bộ bình luận" (migration 0113, [aff_sets.py](../api/src/reels_api/aff_sets.py)): name, opening and closing lines, tags, enabled, priority 1–5, `last_used_at` / `use_count` (bumped when one of its comments is written, for the rotation), creator. Deleted with the Page. Its products are `aff_comment_set_items` (`set_id`, `product_id`, `position` 1–10; a product once per set, in any number of sets). The Page's settings are `fanpages.aff_settings` (JSONB; `aff_sets.DEFAULTS` fills what is missing). Products get `short_name`, `category` and `tags` for them, edited with `PATCH /api/aff-sets/products/{id}` without touching the approval. A video's own choice is `videos.aff_comments_off` / `videos.aff_set_ids`; a post keeps the sets it used (`publications.aff_set_ids`, from its first set comment) and the comments by place (`aff_comment_ids` / `aff_comment_texts`). |
| `article_affiliate_products` | At most two approved Shopee products attached to an article; their links go in the comment the worker writes under its post, never in its caption. |
| `affiliate_products` (the table) | `GET /api/affiliate-products/page` gives one page of the table (`page`, `page_size` 5, 10, 20, 50 or 100, 20 by default, `sort`, the tab `status`, and the filters), with the tabs' counts, the stocks and the categories counted on everything that matches ([product_list.py](../api/src/reels_api/product_list.py)); the list without `/page` still gives every row to the pickers, the board, the CSV and MCP. `POST .../approve` and `.../delete` take ticked ids or that `filter` (a deletion by filter also the number the member saw, 409 `list_changed` otherwise); a bulk deletion takes only the member's own rows ([decision](decisions/2026-11-30-product-table-pages.md)). |
| `affiliate_products` (pictures) | `image_url` is where the picture comes from; the worker keeps a copy as WebP in `products/{id}/` (96px, 256px and large, [product_images.py](../api/src/reels_api/product_images.py), migration 0149): up to 3 products a round, 3 tries a link, 10 minutes apart, the link downloaded by `remote_media` (public addresses only). A member may upload one (`POST .../{id}/image`) or paste a link (`PUT .../{id}/image`); the copy is served by `GET .../{id}/image/{size}` and deleted with the product ([decision](decisions/2026-11-30-product-images.md)). |
| `affiliate_products` (specs) | `specs` (migration 0162, [product_specs.py](../api/src/reels_api/product_specs.py)): a PC part's "Thông số linh kiện" (`part`, `socket`, `ram_type`, `board_size`, `case_boards`, `psu_watt`, `ram_sticks`, `variants_ambiguous`), each with `source[field]` `name`, `manual` or `mcp`; `{}` for anything else. A new or renamed product has its `name` fields read again by a model event; the others stay. The product payload carries it; `PATCH .../{id}/specs` writes fields as `manual` and `POST .../{id}/specs/read` reads the name again (any member, approval kept); MCP `get_product_specs`, `set_product_specs`, `check_buildpc_compat` ([decision](decisions/2026-12-07-product-specs.md)). |
| `buildpc_slots` (compatibility) | [buildpc_compat.py](../api/src/reels_api/buildpc_compat.py) checks each chosen part against the others and its budget (warnings only; those between parts also show in the episode's "Cần xem lại"). A configuration's payload gives each part `compat` and `variant` (migration 0163, which one where the link sells several); `GET /api/buildpc-configs/{id}/compat?product_id=&position=&variant=` checks one product or, without it, the whole set; `GET …/slots/{position}/candidates` ranks the group's usable products for a part ([decision](decisions/2026-12-07-buildpc-compat.md)). |
| `video_affiliate_products` | The products attached to a video, of its platform's kind; deleted with either side. Only an approved product that meets the rules can be added; one that later stops qualifying stays, flagged, and is left out of the copied comment. A Page takes only the Shopee products of its owner's stock (`created_by_id` = `fanpages.owner_id`; for a member of a department, the stock is the director's, [decision](decisions/2026-12-02-director-owns-muse-pages.md)): posting, queueing, attaching to a video or article on such a Page, and adding to its comment sets are refused ([product_owners.py](../api/src/reels_api/product_owners.py)), the comment writer leaves a wrong one out unless it is already up (`affiliate.may_carry`), and `GET /api/affiliate-products/owner-mismatches` lists what breaks the rule ([decision](decisions/2026-11-30-product-owner-per-page.md)). |

Files are not table rows: a video's files live under one storage folder per video, with
server-generated names (retention: [deployment.md](deployment.md#operations)).

**Media cleanup** ([media_cleanup.py](../api/src/reels_api/media_cleanup.py), migration 0138,
[decision](decisions/2026-11-27-media-cleanup.md)): `videos.keep_media` ("Giữ media"), `media_cleaned_at`,
`media_freed_bytes`. A cleaned video keeps every row and its MP4s and thumbnail; its other files are gone, so
`_ensure_renderable` and `duplicable` (render, "Nhân bản y hệt", shuffles, TikTok versions, their MCP tools) refuse it
with `media_cleaned` (409) and "Đã dùng trong nhóm" skips it. Due: approved, last live post older than the days, no
open post, queue place, job or editor, not kept, not a winner (3 times the Page's median 48 h views) nor the source of
a copy made within the same days.

Planned:

| Entity | Key contents |
|---|---|
| KnowledgeDoc | one per knowledge document type; editable content (no approval state) |
| FoodItem | food, main nutrients, benefits, who should avoid it, source URLs, `draft` / `approved` status |
| Video additions | content language (`vi` now, `en` later) |

### "Bài đăng" board

**Reels posted outside the app** ([meta_sync.py](../api/src/reels_api/meta_sync.py),
[decision](decisions/2026-11-14-meta-suite-sync.md)): between jobs, the worker imports each Page in use with
`sync_external_posts` on, hourly (`sync_tried_at`) or when "Đồng bộ ngay" asked (`POST
/api/channels/fanpage/{id}/sync-now`, `sync_requested_at`): `facebook.page_reels` reads `/video_reels` and `/videos`
since `last_synced_at` less 2 hours (30 days back the first time), published only, following `paging.next` only on
Graph's host. A reel the app has (by `external_id` or `remote_id`) is skipped; a new one is a `meta_suite` post,
published, recorded under the Page's owner, with its caption, length, cover and time (`api`), matched as a pasted link
is: `confirmed` with its video, else `suggested` (`suggested_video_id`, `match_score`) or `unmatched` with none. It is
read at once like any reel. The Page's linked Instagram account is imported in the same round (`instagram.account_reels`, Reels only, [decision](decisions/2026-11-25-instagram-import-and-page-check.md)). `GET /api/posts/unmatched` lists those with no video, `POST /api/posts/unmatched/confirm`
takes the suggestions, `PATCH /api/posts/{id}` sets `video_id` (null: back to "Chưa khớp") or `match_status`
`external` ("Video ngoài": a board row of its own) or `ignored` (hidden, never read again). A post may have neither a
video nor an article only as `meta_suite` or `manual_link` (the `one_target` check, migration 0089); readings of
comments and the Page's dashboard keep to posts with one.

[comment_tracker.py](../api/src/reels_api/comment_tracker.py) builds `GET /api/posts/comments` ("Bình luận" of
"Bài đăng", read only): each Facebook reel live within 3 days with its saved and written "Bình luận thêm", what is
left (the first comment included), a state, its place in the worker's queue (`post_comments.due_posts` order) and a
rough end time walking that queue with the average rest, the 5-minute gap between videos and the Page's 100 a day;
plus each Page's count today. `owner=me` keeps the posts the member made or that are on a Page they own.

[posts_board.py](../api/src/reels_api/posts_board.py) builds `GET /api/posts/board` (tab, platform, channel, missing_on,
owner, date range, sort, q, cursor, limit) from every rendered video and its posts on Facebook, TikTok and YouTube:
a post's board state is its status, `pending` read as `publishing` (or `failed` when the video's last `publish` or
`tiktok_publish` or `youtube_publish` job failed), `deleted` as `removed`, a scheduled reel past its time as `published`, a private YouTube upload (`private`) as `scheduled`; a cell shows the
first of published, scheduled, publishing, pending_link, failed, removed. `GET /api/posts/videos/{id}` lists one
video's posts (a Facebook post with its "Bài đăng" payload for its actions). `POST /api/posts/pending` ("Tải MP4"),
`POST /api/posts/links/preview` and `POST /api/posts/links` (paste), `PATCH|DELETE /api/posts/{id}` (cancel a wait, edit
a recorded link or time, take a recorded post out). [post_links.py](../api/src/reels_api/post_links.py) reads a link
(TikTok, YouTube, Facebook; a short link followed at most 3 hops and only within the platforms' hosts), asks oEmbed
(`TIKTOK_OEMBED_URL`, `YOUTUBE_OEMBED_URL`, no key, 8 s, in the request: a member waits for the preview) and matches
the video: text 0.6 (token-set ratio on text without marks, hashtags or emoji), length 0.3 (left out when unknown, as
oEmbed gives none), time from render 0.1; chosen at 0.85 and 0.10 ahead of the next, suggested from 0.50. Part 1 of
the spec. **TikTok views** (part 4, [decision](decisions/2026-11-14-tiktok-views.md)): a TikTok post on an account
whose connection was granted `video.list` (asked for only with `TIKTOK_VIDEO_LIST=1`) is read like a YouTube one,
through `/v2/video/query/` 20 ids at a time with its owner's token (`metrics.measure_tiktok`; its `create_time` is the
posting time unless typed; missing twice an hour apart, removed); the board labels its numbers "OAuth". Any other
TikTok post takes "Nhập view", `POST /api/posts/{id}/metrics/manual` (`views`, optional likes, comments, shares and
`captured_at`), a reading with `raw = {"manual": true}` that settles the marks it passed.

## Video Pipeline

- **Jobs and the worker** ([worker.py](../api/src/reels_api/worker.py),
  [jobs.py](../api/src/reels_api/jobs.py)):
  - Only one worker takes jobs: it holds a Postgres advisory lock for its whole life. During a
    deploy the new container waits until the old one has exited, then takes over.
  - Jobs are claimed one at a time, oldest first; "Hủy" works only on a queued job and waits for a
    claim in progress.
  - Each job runs in its own child process and process group. After 15 minutes the worker kills
    the whole group (including FFmpeg) and marks the job failed; the next job runs without a
    restart.
  - A job still marked running when a worker starts belonged to a worker that died: it becomes
    failed ("Worker khởi động lại giữa chừng") and is never re-run automatically, to avoid
    unplanned Claude spending. Members press "Thử lại", which always creates a new job. The
    exceptions (`worker.RERUN_AFTER_RESTART`) cost no AI money and are queued again once by
    themselves (`params.after_restart`, `retry_of_id` the cut job, so Telegram says nothing): an
    Instagram post (`ig_publish.py` never posts twice), a render (narration already made is reused)
    and a Facebook check (a read). Cut off again, the job stays failed and waits for "Thử lại".
  - Retrying a script or clone job whose script was saved does nothing: no new Claude call, no
    overwritten edits. The "script" job of a Build PC episode (`videos.buildpc`) writes only the narration, the caption
    and the title options of the episode's own scenes (`jobs.write_buildpc_voices`); `buildpc.written` keeps a retry from
    calling again, and no photo search follows it.
  - The worker waits instead of crashing while the `jobs` table does not exist yet.
- **Locking and saving:** a video with a queued or running job cannot be edited or deleted; the
  database allows only one such job per video. Every change locks the video row, so edits and new
  jobs for one video happen one after another. Each field saves on its own, so two members editing
  different fields never overwrite each other; on the same field the last save wins.
- **Pre-render checks** ([script_rules.py](../api/src/reels_api/script_rules.py)) block
  only real errors (missing photo, text the renderer would refuse or that overflows its box, scene
  length outside 1–10 s, total over 150 s, no content scene) and only warn about departures from the
  channel formula and banned words. Text checks and previews use the renderer's own text-box code,
  so what passes here renders there.
- **Previews and thumbnail:** a scene preview is the photo fitted to 1080×1920 as the render fits it (cover-cropped,
  or laid over its blurred copy by "Khung ảnh", the same `reels_render.framing` code) with the
  renderer's text box and the MP4's colour subsampling, so the title-scene preview matches the
  MP4's first frame. The video thumbnail is the title-scene preview, redrawn whenever its photo
  or text changes.
- **"MP4 chưa cập nhật":** each render stores a fingerprint of what changes the MP4 (scene texts,
  seconds, photos, order, MP3, volume, narration). The label shows when the current data no longer matches;
  captions, hashtags, keywords, and image prompts do not affect it. A failed or cancelled re-render
  keeps the previous MP4.
- **Narration** ([tts.py](../api/src/reels_api/tts.py)): Claude writes a voice text per
  scene (the title scene too); members edit it, and one switch per video turns narration off. A
  scene reads its voice text only; with an empty voice text it reads its on-screen text, cleaned for
  speech (`videos.screen_speech`: no markup or list number, each line a sentence; the title scene
  whole), and with neither it is silent. The api sends this as `spoken_text`, which the preview reads
  too. The render job calls ElevenLabs only for a scene whose stored MP3 was made from a
  different spoken text, voice, or model, and commits each MP3 at once, so a retry or re-render
  pays only for what changed; editing the on-screen text remakes the narration only of a scene that reads it. Once made, the scene card plays it and shows the lengthened scene. Narration not made
  yet cannot be measured, so a total over 150 s is caught by the render job after it is made.
- **Narration keys** ([source_keys.py](../api/src/reels_api/source_keys.py) `chain`, [jobs.py](../api/src/reels_api/jobs.py)
  `narrate`): each of ElevenLabs, Gemini and VieNeu may have more than one key, all the team's (Cài đặt › AI và nguồn
  tư liệu › Giọng đọc). A scene tries, in order, the main key (the `.env` key when none is saved), the backup keys
  under it, then the `.env` key if not tried yet. A key at fault moves on (`TtsError.key_fault`): a wrong or revoked
  key (401, Gemini's API_KEY_INVALID), one not allowed (403), or one out of quota (Gemini's daily 429, ElevenLabs'
  402 or "quota", which it says with HTTP 401 `quota_exceeded`, VieNeu's trial daily 429 or 402/credit). The failure
  is kept on that key (`source_keys.mark`, committed at once) so its row on Cài đặt says why and when; the key's next
  successful read clears it. A per-minute limit (Gemini still waits it out on the same key), a server or network
  error, or a missing voice fails at once and marks no key. A key that failed once is skipped for the rest of the
  job; the next job starts from the top. Every key failing: the job fails saying how many keys were tried. With one
  key the reason is that key's own. AI photos, photo edits and a sample's words keep using the main key alone
  (`source_keys.get`).
- **Posting to Facebook ("Đăng lên Facebook"):**
  - The `publish` job uploads the current MP4 with the saved caption and hashtags. An MP4 out of date
    with the edits is refused, and so is an MP4 the chosen Page already holds. A new render, or the
    same MP4 after its post was cancelled or deleted, makes a new `publications` row.
  - Scheduling uses Facebook's own scheduling, so the file is uploaded at once, the worker has no posting
    timer, and a later re-render never changes what was scheduled. Facebook then publishes by itself,
    so the app counts a scheduled post as published once its time has passed. Changing the time is
    done in Meta Business Suite.
  - **Queue and plan:** `page_queue._slot_for` gives a video its plan idea's time when free, else the first free time no
    other plan idea holds (until 2 hours before it); `publish` answers 409 `slot_taken` for a post within 30 minutes of
    another of the Page unless `allow_overlap` ([decision](decisions/2026-11-27-queue-respects-plan.md)).
  - **The Page queues** (the "Lịch đăng" tab of a Page's dashboard on "Quản lý kênh", and "Thêm vào hàng chờ" on the video). Once a minute, beside the post checks, the worker's `page_queue.fill` gives
    each Page in use whose last token check worked, and whose queue is not empty, at most one post: the first
    video of its queue that can go is given the Page's next free posting time (its own `post_times`, else its
    group's) between 30 minutes and 48 hours ahead. A time is free when no open post of the Page is within 30
    minutes of it, so a post scheduled by hand takes its time too. The worker then makes the `publications` row
    (pending, scheduled at that time, made by the member who queued it) and a `publish` job, exactly what "Đăng"
    with "Hẹn giờ" makes, and deletes the queue row. A video that cannot go (no or an outdated MP4, the Page
    already holds this MP4, a job or a post on its way) stays in the queue with the reason (`error`) and the next
    one goes instead. Only 48 hours are filled because Facebook keeps the MP4 sent with a scheduled reel. Nothing
    in the request calls Facebook: `POST /api/queue` (`{video_id, fanpage_id?, auto_comment}`; without a Page,
    the member's own Page in use of the video's topic group, the shorter queue of two), `DELETE
    /api/queue/items/{id}` (the member who added it or the Page's owner), `POST /api/queue/pages/{id}/order` and
    `PATCH /api/queue/pages/{id}` (`knowledge_topic_id`, `post_times`, `schedule_timezone`, which needs own times, and `convert_times` to read the times as the same moments in the new zone; a post the queue makes keeps its slot in `publications.slot_local` / `slot_timezone`, migration 0135, and the dashboard marks it `off_slot` when the Page's times or zone no longer have that moment; decision [2026-11-26-schedule-timezone](decisions/2026-11-26-schedule-timezone.md); the Page's owner only), `GET /api/queue`
    (every Page in use with its free times and queue) and `GET /api/queue/videos/{id}`.
  - **Checking a post against Facebook.** Nothing tells the app about a change made in Meta Business
    Suite or a reel Facebook drops, so a `check` job reads the reel and records what Facebook says:
    live (published, or scheduled with Facebook's time), or closed, as with "Xóa", deleted if it may
    have been public, else cancelled, with nobody as who closed it. One still processing is left as
    it is, and the check never changes anything on Facebook. The worker queues one check of each
    scheduled post 10 minutes after its time (`queue_post_checks`, looked for every minute), once per
    scheduled time even if it fails, and not while the video has a job; a member queues one any time
    with "Kiểm tra", `POST /api/posts/{id}/check`, for a scheduled, published or deleted post.
  - **Only a Page's owner posts to it**: `POST /api/videos/{id}/publish`, `POST /api/articles/{id}/publish` and
    `POST /api/queue` with a `fanpage_id` refuse any other member with 403 `not_page_owner`, naming the owner, and
    a Page with no owner with a pointer to "Nhận Page" (`ownership.ensure_page_owner`); `GET /api/articles/options`
    lists only the member's own Pages. A post is taken down by whoever posted it or by its Page's owner
    (`ownership.ensure_can_take_down`).
  - **"Hủy đăng" and "Xóa"** are one endpoint, `POST /api/posts/{id}/take-down`. A post Facebook never
    received (no `remote_id`) becomes cancelled in the request, its queued `publish` job cancelled.
    Any other queues an `unpublish` job, also replacing a queued `publish` job; a running job refuses
    with 409. The job reads the reel's status and deletes it (`DELETE /{video-id}`), and ends the post
    as deleted if the reel was ever public, else cancelled. A reel Facebook no longer has counts as
    gone: a 404, or the 400 (#100) Facebook really answers, which it also gives a token that lost the
    reels, so that answer counts only while the same token still reads another reel of the Page the app saw
    live (`facebook._gone`, `Page.witnesses`); otherwise the state is unknown. The "Kiểm tra" and "Thử lại"
    reads follow the same rule, and "Kiểm tra" also re-reads a post marked deleted: one Facebook still has goes
    back to published or scheduled.
    "Sửa link reel" (`POST /api/posts/{id}/reel-link`, by whoever posted it or the Page's owner) is for a post whose
    saved `remote_id` is not the reel on Facebook: it saves the id read from a pasted reel link and queues a check
    that reads that reel. Nothing is kept of the old id but a server log line. A status read or delete that fails fails the job
    and leaves the post as it was.
  - **Never a second post by accident.** The reel's id and its MP4 are saved before the upload, and the moment
    Facebook is asked to publish is saved before asking. A retry reads the reel's status first,
    because an attempt may have reached Facebook whatever it reported. A live reel needs nothing,
    and the app records what Facebook says. One Facebook was asked to publish and is still
    processing is waited for. A reel holding the current MP4 is finished again; whether a second
    finish is harmless is assumed, because the docs do not say. A new reel is made only when the old
    one is gone (as above), refused, or not fully received, or when it holds an older render and
    was never asked to publish, or was asked over 30 minutes ago. A status read that fails or says
    nothing fails the job and posts nothing.
  - The job repeats the MP4 and time checks, because "Thử lại" skips the endpoint.
  - The job locks the video like a render, for the minute or so it takes.
  - `GET /api/posts` ([routes_posts.py](../api/src/reels_api/routes_posts.py)) reads
    every Facebook post for `/posts` (list and calendar), with the video's `thumbnail_url`, `busy`
    while the video has an active job, and `attempt` for a pending post: `working` until its
    video's last publish job fails, then `failed` with that job's `job_id` (what "Thử lại" sends to
    `POST /api/jobs/{id}/retry`) and `error`; null for any other post. The calendar loads every row, keeps the
    scheduled and published ones and groups them in the browser, which is enough at 1–3 videos a day.
  - **A post's numbers** ([metrics.py](../api/src/reels_api/metrics.py)) are read by the worker
    between jobs, not by a job: a reading writes only numbers, so it never locks the video and is
    not listed under Jobs. Every 5 seconds the worker reads up to 3 due Facebook posts, asked ones
    first, then the most overdue, and the due YouTube Shorts in one Data API call (50 ids, with
    `YOUTUBE_API_KEY`; none without it). A post is due as soon as it is live, then at
    `next_snapshot_at` ([decision](decisions/2026-11-14-post-readings-schedule.md)): hourly in its
    first 48 hours (every 15 minutes while it is up 50 % or 2.000 views since the reading before),
    every 6 hours to 7 days, daily to 30 days, weekly to 90 days, then never; the 1h, 24h, 48h, 7d
    and 30d marks are read on the dot. Each reading adds a `post_metric_snapshots` row and settles
    the marks the post has passed (`views_1h` … `views_30d`): the reading within the mark's
    tolerance (0.5 h, 2 h, 3 h, 12 h, 24 h) nearest to it, else, once past the tolerance, the line
    between the readings around it (named in `marks_estimated`); a mark once set stays. Facebook's
    first reading at least 48 hours after it went live, if within 72 hours, is still kept as its
    `48h` row of `post_metrics` (the KPIs and medians). A failed reading records the reason and is
    tried again an hour later; a Facebook reel that does not read is never taken for removed here
    (only a check decides that). A YouTube Short missing from two answers an hour apart is marked
    `deleted` (looked at daily for 7 days, published again if it comes back); YouTube's time
    replaces the post's unless the member typed it. A private YouTube upload (`private`, see
    `youtube_connections`) is read hourly from its planned time (`scheduled_at`) for 14 days:
    missing, it stays private; found, it is public, so it becomes `published` and its planned time
    is dropped. "Cập nhật view" on a post,
    `POST /api/posts/{id}/metrics`, only sets `metrics_requested_at` for a public post (409
    otherwise), so a request never calls Facebook; the worker reads it within seconds, even past
    90 days. The board's "Cập nhật view", `POST /api/posts/metrics/refresh` with the shown videos,
    asks the same for their out Facebook and YouTube posts (at most 200), once per 5 minutes per
    member (`users.views_refreshed_at`, 429 otherwise). Opening "Bài đăng" calls `POST /api/posts/freshen`, which asks the same
    for every post still followed whose last reading is over 15 minutes old and not asked yet (`{"asked": n}`). Every post payload has `metrics`: `latest` and `at_48h` (each
    null until read), `error`, `pending` while an asked reading has not run, `analysis`, and
    `length_seconds` with `scenes` (the post's `scene_marks`; null and empty for older posts).
  - **Watch time and retention.** The same Video Insights call also asks for
    `blue_reels_play_count`, `fb_reels_replay_count`, `post_impressions_unique`,
    `post_video_avg_time_watched`, `post_video_view_time`, `post_video_followers` and
    `post_video_retention_graph`, so they cost nothing more to read. The curve is kept as fractions in
    segment order (values above 1.5 are read as percent). A reading's payload adds
    `avg_watch_seconds`, `view_time_seconds`, `watch_ratio` (the average over the posted length, the
    last scene mark's end; it can pass 1 because replays count) and `retention`. "Phân tích" spreads
    the curve's points evenly over the reel's length and lays the scene marks over it. The names and
    shapes come from Meta's docs and are tested only against the fake service; `facebook.reel_insights`
    is the one place to change if a real Page answers differently.
  - **The affiliate comment** ([post_comments.py](../api/src/reels_api/post_comments.py)) is written by the
    worker the same way, between jobs: up to 3 due posts every 5 seconds, asked ones first. Its text is the
    video's pinned comment as it renders at that moment (the title, the scenes numbered from 1 and its survey line, [pinned.py](../api/src/reels_api/pinned.py)), then "name: link" for each attached product that is approved and still meets the
    rules (`affiliate.comment_text`); a Shopee product's link is the Page's own when its owner set a Shopee
    account (made once with `generateShortLink` and kept in `affiliate_links`), else the link a member
    pasted, and a Shopee failure is recorded like a Facebook one. A post is due when it was made with "Tự bình luận" (`auto_comment`, the
    default in "Đăng"), has been live 2 minutes and has had no attempt, or when a member asked with "Bình luận
    ngay" / "Cập nhật bình luận", `POST /api/posts/{id}/comment` (409 unless live). The attempt is stamped
    before Facebook is asked; a comment already written is edited, never written again, and a retry after a
    lost answer first looks for the Page's comment with the same text. Then the video's "Bình luận thêm"
    (`videos.extra_comments`, up to 12, set on "Nội dung đăng" with `PATCH /api/videos/{id}`) are written under the
    reel in order, one Facebook write per worker turn with the Page resting between them (`fanpages.comments_next_at`, migration 0104: 45–75 s after the first comment and between the extras, a minute after a video's last one before the Page starts another video's; a rest is a request dated ahead in `comment_requested_at`; at most 100 comments a Page a day in Vietnam time, `comments_day`/`comments_count`), each kept by place in `publications.extra_comment_ids` / `extra_comment_texts` (migration 0080):
    edited when its text changed, written once, and one removed from the video is left on Facebook. By the reel's age
    (`post_comments.stage`, from its live time): in the first 24 hours every one goes up in that run; from then to 3
    days one new comment a day, the next set for a random time of 9h–21h Vietnam time the day after (a daily comment
    due outside those hours is moved into them without an attempt); after 3 days no new one, only edits. Saving a changed
    pinned comment or "Bình luận thêm" asks the worker by itself for each live post that already has a comment
    (`post_comments.ask_after_edit`; not a post never commented, not a "Đã dán link tay" video, and a post resting
    keeps its time), so no "Cập nhật bình luận" is needed. Facebook does
    not let an app tag (@) people, so an "@name" is plain text. A failed attempt (or no text to write)
    is recorded and waits for a member. Products are attached on the video page before posting, or on
    `/affiliate` after, with `PUT /api/affiliate-products/videos/{id}`; changing them asks the worker to edit
    each live post's comment. A change to a product itself (its link, name or other fields, approval, removal, or the worker's daily check dropping it or finding a new product page) does the same for every live post whose video or article carries it (`affiliate.ask_comment_refresh`); a changed link also drops the Page-account short links made for it so the edit makes them again. `GET /api/affiliate-products/videos` gives each video its live posts (`posts`:
    the Page or TikTok account, its owner, and `has_shopee_account`, `affiliate.page_account` as the comment
    uses it), `mine` (posted by the member or live on a Page or account of theirs) and, per attached Shopee
    product, `commission`: for each Page, `affiliate.commission_to` (`page_account`, `saved_link` or `no_link`,
    the same choice `link_for` makes) and whose it is. A video marked "Đã dán link tay" (`videos.manual_comment`, migration 0072,
    `PUT /api/affiliate-products/videos/{id}/manual`) is skipped by the comment worker, its product changes ask
    for no edit, and "Bình luận ngay" on its posts answers 409: a member pasted its links on Facebook. Every post payload has `comment` (`state`: off, waiting, pending, done or failed;
    `auto`, `error`, `text`, `at`, and `links`). Members still pin the comment on Facebook. `links`
    (`post_comments.link_state`, also on each of `GET /api/affiliate-products/videos`'s `posts`) says whether the
    Page's comments under the reel hold a Shopee link (`shopee.has_link`, with or without `https://`): `yes` when the
    texts the app wrote or the Page's own comments last read on Facebook (`publications.own_comment`, migration 0108)
    hold one, `updating` while the app is asked to write or edit, `missing` when the Page commented without one,
    `none` before any comment, `unknown` when nothing was read and the app does not comment (a video pasted by hand
    on an old reel), `off` off Facebook.
    After the "Bình luận thêm" come the Page's "Bộ bình luận" comments ([aff_sets.py](../api/src/reels_api/aff_sets.py),
    decisions 2026-11-19-aff-comment-sets): 1–3 sets a post (`sets_per_post`), each an opening line, one numbered
    line per usable product (`line_format`, at most `products_per_comment`, a product already in an earlier set of
    the post left out, cut under 8000 characters) and a closing line, with the same links as the pinned comment
    (`affiliate.link_for`). The sets are the video's own choice (`PUT /api/aff-sets/videos/{id}`) or the app's
    (`aff_sets.choose`): enabled sets with at least 3 usable products, the one whose tags (and its products') appear
    most in the video's title, scenes and topic first, the rest the sets free to use in turn, each video starting the cycle at its own place (so videos not posted yet show different sets, decisions 2026-11-20-aff-sets-in-turn), a set used on the Page within
    `no_repeat_days` only when nothing else is left (`rotate`: rotation only; `random`: weighted by priority with the
    video's id as seed, so a preview stays true). The first set comment waits a random `first_delay` (5–10 minutes)
    after the last food comment, the others `delay` (3–7 minutes) apart, as a request dated ahead while the Page
    writes other reels' comments (`post_comments._pause`); they follow the reel-age stages and the 100-a-day cap like
    any comment. A set comment Facebook refuses is tried again by itself after 1, 3 and 10 minutes
    (`post_comments.AFF_RETRIES`, counted in `publications.aff_retries`, migration 0114; reset by a success, "Bình
    luận ngay" and "Đăng aff ngay"), then waits for a member. The first one written keeps the post's sets; an edited set or product asks the posts that used it
    to edit their comment (`aff_sets.ask_set_refresh`, also from `affiliate.ask_comment_refresh`). `GET
    /api/aff-sets?fanpage_id=` is the Affiliate tab (sets, settings, the group's products), `PUT
    /api/aff-sets/settings/{fanpage_id}`, `POST`/`PUT`/`DELETE /api/aff-sets[/{id}]`, `POST /api/aff-sets/{id}/duplicate`
    and `POST /api/aff-sets/generate` ("Tạo tự động từ kho": the group's usable products cut by group, at random or
    mixed, a different opening line each, `dry_run` to preview); `GET /api/aff-sets/videos/{id}` is the video's
    plan per Page with its live posts (`posts`: written of total, `next_at` while it waits, the error), and `POST
    /api/aff-sets/posts/{id}/now` ("Đăng aff ngay, bỏ chờ") asks the post's next comment for the worker's next round
    instead of after the Page's wait (the Page's minute between videos, the day's cap and the day's hours for an
    older reel still hold). `GET /api/fanpages` gives each Page `aff_sets` (`aff_sets.summaries`: on or off, sets,
    usable sets, sets a reel). "Nhập file" also reads optional columns "Tên ngắn", "Nhóm" and "Tags" (tags split by
    `,`, `;` or `|`; an empty cell keeps what is saved), and the CSV export writes them.
  - **Shopee** ([affiliate_rounds.py](../api/src/reels_api/affiliate_rounds.py), [shopee.py](../api/src/reels_api/shopee.py))
    is the worker's too, between jobs: the suggestions of one asked video per round (a new script asks by itself
    when its writer has a Shopee account; "Tìm sản phẩm" is `POST /api/affiliate-products/videos/{id}/suggestions`,
    shown by `GET` there, "Chọn" is `POST .../choose`), searched with the asking member's account. A video's and an
    article's payload carry `suggest` (`state`, `error`, `at`: when the last search finished); the page reloads the
    suggestions when `state` or `at` changes, since a search can finish before the page ever sees it pending. Up to 10
    products added by a pasted link (`POST /api/affiliate-products/links`, or on the video
    `POST /api/affiliate-products/videos/{id}/links`, which also works without an App ID and then leaves a draft
    holding only the link) or imported from Shopee Affiliate's
    file (`POST /api/affiliate-products/import`, read in the request, no Shopee call) that wait to be read
    (`lookup_requested_at`): the item id comes from the link, a short link (s.shopee.vn) only asked for its
    redirect, then `productOfferV2` fills name, shop, stars, sales, price and commission, with the member's own
    account or else any member's; a failure is kept in `lookup_error` until "Lấy lại thông tin"
    (`POST .../{id}/lookup`) or an edit by hand; up to 5 approved API products whose last check is a day old; and up to 2 accounts whose orders were last read a day
    ago (the last 30 days, kept by order and item). Each failure is recorded where members see it and waits.
  - **Visitors' comments** ([comments_inbox.py](../api/src/reels_api/comments_inbox.py),
    [routes_comments.py](../api/src/reels_api/routes_comments.py)) are read by the worker too, between jobs: each
    round reads the comments of up to 3 live posts of the last 14 days due a reading (every 30 minutes). The Page's
    own comments are not kept, only whether one holds a Shopee link (`own_comment`: `link`, `no_link` or `none`;
    the same request, no extra Facebook call). A reel with more comments than one reading holds (100) keeps a
    `link` it saw before and does not turn a finding of none into `none`. `GET /api/comments` lists the newest 300 (`state=open`: not answered or hidden;
    `whose=mine`: under a post the member made or on a Page they own), with the reel, its Page and the Pages whose
    reading failed; Bài viết uses it to pick the comment a "Trả lời bình luận" article answers. The worker writes
    nothing to Facebook for them: the "Bình luận" page that answered, hid and set comments aside is gone (decisions
    2026-11-10), and a reading never writes the reply columns.
  - **Replies to visitors' comments** ([comment_replies.py](../api/src/reels_api/comment_replies.py), MCP
    `reply_comment`, [decision](decisions/2026-12-01-comment-reply-mcp.md)) are the one thing that is not left to the
    worker: the request checks the Page's owner, the group's banned words, the products' owner and the limits under a
    lock on the Page's row, commits the call as `sending` in `comment_reply_log`, and only then asks Facebook once. An
    attempt whose answer was lost is looked for among the comment's replies before anything is sent for it again.
  - **Each Page's check** ([fanpages.py](../api/src/reels_api/fanpages.py)) is done by the worker the
    same way, between jobs and not as a job: every 5 seconds it checks up to 3 due Pages in use,
    asked ones first. A Page is due when never checked (just connected, or given a new token, which
    clears the last result), 12 hours after its last check, or when asked. A check reads the Page
    with its own token and records the error in Vietnamese, or keeps the Page's current name and its
    followers (on the Page and as that day's `fanpage_followers` row); it never changes
    `updated_at`, which is a member's change. A failed check waits like any other, never looping.
    "Kiểm tra ngay", `POST /api/fanpages/{id}/check`, sets `check_requested_at` (422 for a
    stopped Page) and clears `checked_at` of the Page's live Facebook and Instagram posts, so the worker checks them again; opening "Quản lý kênh" calls `POST /api/fanpages/freshen`, which asks it for every Page in use
    checked over 15 minutes ago and not asked yet. `GET /api/fanpages` gives each Page `check` (`checked_at`, `error`, `pending`,
    `followers`, and `followers_this_week`, counted from the last number before this week's Monday,
    null until there is one) and `scheduled_posts`, its posts still waiting for their time, which a
    broken token leaves without "Kiểm tra" or "Hủy đăng". The video payload's `fanpages` carry each
    Page's last `error`, so "Đăng" warns before posting to a broken one, and its `owner`, the name of
    the member who connected (or last turned on) the Page. A check whose token works
    also reads the Page's last 7 days of Page Insights into `fanpage_insights`; a refusal (no
    `read_insights`, a retired metric) is kept as `insights_error`, never as a broken connection.
    The list gives each Page `insights` (`last_7_days` sums and `error`), and
    `GET /api/fanpages/{id}/insights` its last 30 days with the followers of each day.
    `GET /api/fanpages/{id}/instagram-dashboard?days=7|28|90` is the same for the linked Instagram account (404 without one):
    figures against the period before, the days, followers, the audience and `insights_error`;
    `upcoming.posts[].instagram` of the dashboard is `pending`, `scheduled`, `published` (the video's own non-cancelled Instagram post on the Page), `auto` (the Page's `instagram_auto` will follow Facebook) or null.
    `GET /api/fanpages/{id}/instagram-content?days=` lists its Reels with their latest reading;
    `GET /api/fanpages/{id}/compare?days=` puts each video's Facebook and Instagram numbers side by side;
    `GET /api/fanpages/{id}/best-times` names the Vietnam hours (at least 2 posts each, at least 6 posts a platform) the Page's
    posts of the last 90 days were watched most, per platform. `GET /api/fanpages` adds `alerts` to each Page: a platform whose
    views of the last 7 days (ending two days ago, Instagram's data lags) are half or less of the 7 days before
    (`fanpages.trend_alerts`; the week before needs 300 views, and 5 days with a number each).
    `GET /api/fanpages/{id}/dashboard?days=7|28|90` ([page_dashboard.py](../api/src/reels_api/page_dashboard.py))
    is one Page's dashboard, worked out on each request and never stored: the period is the last `days` days in
    Vietnam time, today included, and each figure (`value`, `previous`, `change` as a fraction, null with nothing
    to compare) is set against the same number of days before it. `series` has every day of the period with its
    Page Insights numbers, its followers reading and the app's posts that went live that day; `totals` sums views,
    reach and engagements, counts the posts and gives `followers_gain` (the last reading in the period less the
    last one before it); `post_numbers` sums reactions, comments and shares and weights the average watch time by
    views over the latest readings of the period's posts (close to, not exactly, what the Page earned then);
    `latest_post` is the newest live post with its latest reading; `upcoming` (with `timezone`, the zone of its posting times: the web groups the week by that zone's days and, for a US zone, shows Vietnam's time beside each slot) the posts waiting for their time in
    the next 7 days and the Page's free posting times then (`page_queue.free_slots`). Other `days` are a 422.
    `GET /api/fanpages/{id}/content?days=7|28|90` (`page_dashboard.content`) is the dashboard's "Nội dung" tab,
    also worked out on each request: every Facebook post the app made to the Page that went live in the period
    (Vietnam time), newest first, a reel taken down after going live included as `deleted`. Each row has the
    video, `live_at`, `closed_at`, the reel's `url` (null once taken down), its `latest` reading (`numbers`: views,
    reach, reactions, comments, shares, average watch time, `view_time_seconds` (all plays together, Facebook's `post_video_view_time`; null when it gives none), follows, `measured_at`; null until read), `views_48h`
    and `times_median` against the Page's median (analytics.py), `can_refresh` (a reel on Facebook, for "Cập nhật
    view", which stays `POST /api/posts/{id}/metrics`), `pending` and the last reading `error`; `median` gives the
    Page's median, sample count and the samples it needs. Sorting, the chosen columns and the CSV file are the
    web's, from these rows.
    `GET /api/stats?days=7|28|90&platform=facebook|instagram&page_ids=1,2` ([page_stats.py](../api/src/reels_api/page_stats.py),
    [routes_stats.py](../api/src/reels_api/routes_stats.py)) is the "Thống kê" page: one row per Page (the ids asked for, or
    every Page; on Instagram only those with a linked account), each built from the same functions as the Page's own
    dashboard (`dashboard`, `gate`, `content`, `best_times`, `instagram_dashboard`, `instagram_content`), so a row always
    agrees with it. A row has the dashboard `totals` (with the previous period as an absolute number), the posts' comments
    and shares, `share_per_view`, `view_time_seconds`, the 48-hour `gate`, `winners`, the posts still `measuring`,
    `best_times` and, on Facebook, `duration_buckets`: the Page's median views at 48 hours of the posts in the period by the
    video's own MP4 length (`Video.mp4_seconds`; `<45s`, `45–60s`, `>60s`, an edge going to the longer bucket), only live
    posts read at 48 hours, `null` under `MIN_SAMPLES` posts, `best` on the highest median (ties all) when two buckets have one. Pages are compared, never added up: nothing is summed across Pages, and a number a Page does not have is
    null. Not read from Facebook, so not columns: unique viewers, impressions, watching for 1 minute, followers against
    non-followers (decision [2026-11-25-stats-page](decisions/2026-11-25-stats-page.md)).
    `DELETE /api/fanpages/{id}` removes a stopped Page with no post at all (409 otherwise), its
    followers and numbers going with it; each listed Page carries `posts`, its count of posts.
  - **What the numbers mean** ([analytics.py](../api/src/reels_api/analytics.py)) is worked out from
    the `48h` rows when asked, never stored. Each Page's median views is taken over its posts that
    went live in the last 60 days; a post is compared with it (its multiple of the median) once the
    Page has at least 5 measured posts. A cancelled or deleted post counts in no median and no weekly
    KPI; its own `48h` and `latest` rows stay, as history. `analysis` gives the Page's median and sample count, the
    post's multiple of it and its share/view at 48 hours. `is_winner` is true from 10× the Page's median
    (`analytics.WINNER_TIMES`); worked out when shown, never stored (dropped 2026-11-03, brought back that way
    2026-11-24, see decisions/2026-11-24-winner-gate-docs.md). `GET /api/videos` gives each video its topic group, its plan day and
    `post`: its live or scheduled Facebook posts in one line (`state` posted or scheduled, the Page and
    time of the post with the most views or the next one set, how many Pages, the `latest` views of
    every live post added up, and that post's 48-hour shares, share/view, `share_met` and multiple of
    the median). The posts, their readings and the medians are read once for the whole list.
    `GET /api/posts/kpis` gives this week and last, Monday to Sunday in Vietnam time (a fixed UTC+7,
    which has no daylight saving): posts measured, median views, and how many reached
    share/view ≥ 0.2 % of those with both numbers.
    null until read), `error`, and `pending` while an asked reading has not run.
- **30-day plan:** `/api/plans/{group}` reads and changes a group's plan (start date, ideas per
  day, posting times, video target, prompt; ideas added, edited, moved and deleted under
  `/api/plans/items/{id}`, a null `day` being the Backlog; `POST .../items/delete` deletes the chosen ideas at once,
  all or none: every one must be in the group and the member's own; `PUT .../items` replaces the 30 days and
  keeps the Backlog; `POST .../backlog` adds a previewed file's ideas to the Backlog, skipping topics
  already there). `POST .../import` only reads a file and answers the preview (a file without days
  can only go to the Backlog); `POST .../generate` queues the plan job, whose result waits in
  `plan_draft`. Each idea carries `suggested_post_at` (its day at the posting time of its place,
  until that time is past) and `post_at` from its post; `GET /api/plans/{group}` also gives each
  idea's Facebook posts that went live with their 48-hour numbers only (never `latest`), compared
  with `analytics.medians`, read once for the whole plan, and `analytics.SHARE_GOAL`.
  `GET /api/plans/today` gives each of the member's own groups (`routes_videos.my_topic_ids`: those of
  the Pages they own and use) whose plan has a today its ideas of today, the last day from today on
  that has a video for every idea, and all its topics; a member with no Page gets none. A video's `plan_idea` carries
  `suggested_post_at`, which "Đăng" starts with. `POST /api/videos`
  takes an optional `plan_item_id`, refused when the idea already has a video or belongs to another
  group; the script job then passes the idea's pain and hook to the prompt
  ([content.md](content.md#script-generation-contract)). The job log names a plan job "Kế hoạch 30
  ngày · <nhóm>".
- **"Tự viết" (hand-written video):** `POST /api/videos` with `mode: "manual"` queues no job and
  makes no LLM call. The group is still required (banned words, team defaults, the plan), but not
  its script prompt. The video is saved with its script at once (`has_script`, `hand_written`).
  [script_text.py](../api/src/reels_api/script_text.py) is the only parser of the format
  ([content.md](content.md#self-written-scripts)): `topic` is the title scene's block (its text is
  also the video's topic and only title option, 3 s; at most 300 characters of text) and `script`
  (at most 5000 characters) gives one content scene per block, each with its text, narration
  ("Đọc:") and photo keywords ("Tìm:"). Each scene lasts 4 s, at most 12 content scenes: more are
  refused, never cut. An empty script gives one empty scene. `source_note` (migration 0144, "" when
  unsaid) keeps where the script came from and is shown on the video page. Image prompts, caption,
  hashtags, affiliates and the self-review stay empty, and no "Tự tìm ảnh" runs. Everything else is
  as for any video: pre-render checks, banned-word warnings, render and posting. `hand_written` is
  in the video payload.
- **The create dialog's script** ([routes_scripts.py](../api/src/reels_api/routes_scripts.py),
  under `/api/video-scripts`, none of them making a video): `POST /preview` returns the parsed
  scenes, the count, an estimated length, the refusal if any and the yellow warnings;
  `POST /import` takes a UTF-8 `.txt` of at most 50 KB and says whether it is in the format (a
  "Đọc:" line: the first block is `topic`, the rest `script`) or a raw transcript; `POST /split`
  queues a `script_split` job ("Chia cảnh từ lời đọc",
  [script_split.py](../api/src/reels_api/script_split.py): the team's LLM, one call, asked once
  more when unusable; the group's script prompt as context and its banned words) and
  `GET /split/{id}` gives its maker the status and the result. The job belongs to the topic group;
  its input and result are in `jobs.params`. One at a time per member; it is not retried from the
  job list. Banned words, healing claims and every word of the narration that differs from the file
  are listed by code beside the AI's own warnings.
- **From a sample video ("Từ video mẫu", [reference.py](../api/src/reels_api/reference.py),
  [routes_references.py](../api/src/reels_api/routes_references.py)):** `POST /api/references/videos`
  takes the topic, the group, the way (`mode`) and either a pasted link, an uploaded file (spooled,
  checked with ffprobe: MP4/MOV/WebM, 3 s to 3 min, 100 MB) or, for `reuse`, a sample learned before;
  it stores the sample row (and the uploaded file), makes the draft video and queues a `learn` job,
  downloading nothing itself. The job prepares the sample once: a link is downloaded (TikTok and
  YouTube through yt-dlp, any other link must be the video file, with the pasted-link rules and a
  100 MB, 180 s limit), up to 16 stills are taken at even steps (540 px wide JPEGs) and the sound goes
  to ElevenLabs Speech-to-Text; no key, a silent sample, or ElevenLabs refusing (a key without the `speech_to_text`
  permission, no quota left, an outage) just leaves the words empty and the job learns from the stills. Then, by way:
  `quick` makes one LLM call with the stills as images that writes the analysis and the script;
  `twostep` analyses first (with the stills; the analysis also describes each still) and writes from
  the analysis without images; `review` analyses and stops, and the member's "Viết kịch bản" (the
  usual `POST /videos/{id}/script`, which queues `learn` for such a video) writes from the analysis as
  edited (`PATCH /api/references/{id}`, refused while one of its videos has a job); `reuse` writes
  from a stored sample, analysing it first only if it never was; `footage` ("Edit từ footage",
  [footage.py](../api/src/reels_api/footage.py)) makes no LLM call: it needs the words (it fails with ElevenLabs'
  reason, or "no key", when there are none), splits them at every pause of 0.45 s or more and every filler
  ("ờ", "à", "ừm"…), splits a stretch over 10 s after the sentence end nearest its middle (else its widest gap),
  pads each stretch (0.12 s before, 0.25 s after, never into a neighbouring word, fillers included; one under
  1 s takes some silence to last 1 s), keeps the first 150 s and cuts each stretch with its sound (AAC) as a
  scene clip with `video_sound` on and its words in the clip's seconds. The first stretch is the title scene,
  its text the topic cut to fit the box; the others have no text box and the words as voice text. The video
  is marked hand-written, narration off, with hard cuts, word captions and ducking; two stretches at least, or
  the job says there is too little speech. When a provider refuses a request
  with images, the job's message says the model may not read images and suggests one that does. After the script is saved, each scene's chosen
  stretch is cut from the stored sample (H.264, no sound, its scene's seconds plus the crossfades and
  2 s spare, at most to the sample's end) and becomes the scene's clip, like an uploaded one; a cut
  that fails leaves the scene to "Tự tìm ảnh", which runs after as for a script. A retry once the
  script is saved does nothing, and a sample already prepared or analysed is never sent again.
  `GET /api/references` lists the samples, `GET /api/references/{id}` gives one with its stills
  (`/frames/<n>.jpg`) and the videos made from it, `DELETE` removes it and its files.
- **Clone ("Nhân bản"):** stores a snapshot of the source as edited at that moment plus the change
  request on the new draft, and copies the source's MP3 as the draft's own file. The source is not
  locked. Cancelling and writing the draft again reruns the same clone.
- **Exact copy ("Nhân bản y hệt"):** `POST /api/videos/{id}/duplicate` (any member, a video with a script) copies
  the video's row, its scenes, layers, sounds and affiliate products, and every file they point at (photos, clips,
  narration, music, thumbnail, a motion scene's files) into the new video's own folder, with no LLM call and no job
  (`duplicate.py`). The MP4 is not copied, so the copy is rendered before it is posted. Its `videos.name` is the
  source's name without any copy suffix plus " (bản N)" (N one past the highest on that base name; `videos.base_name` cuts
  trailing "(copy)", "(bản N)" and "(xáo N)", so copies of copies carry one suffix): lists show `name`, else the title scene's text, else the topic (`videos.video_name`);
  the title scene, drawn on the video, is unchanged.
- **Renaming ([decision](decisions/2026-11-24-rename-video.md)):** `PATCH /api/videos/{id}` takes `name` (trimmed, at
  most 200 characters, else 422; `""` or `null` clears it so lists show the title again). It is metadata only: the
  MP4, `mp4_outdated`, posts and the queue are untouched, and a posted video can be renamed. `GET /api/videos?q=`
  searches `name`, `topic` and the title. `python -m reels_api clean-video-names [--apply]` is the one-off cleanup of
  piled-up suffixes (a dry run unless `--apply`; run by hand).
- **Shuffled copies ("Nhân bản xáo cảnh", [decision](decisions/2026-11-17-shuffle-copies.md)):** `routes_shuffle.py`
  and `shuffle.py`, no LLM call and no job. `POST /api/shuffle/videos/{id}/preview` (`count` 1–20, `lock_last`) draws
  orders of the content scenes (the title scene stays first; `lock_last` keeps the last one and
  `pinned_scene_ids`, "Ghim cảnh", any others in their place): each other than the
  source's, than the first video's and than every earlier copy's, those where at least half the scenes moved first
  from 4 scenes on; up to 6 free scenes every order is listed and drawn from, above that orders are drawn at random.
  `POST /api/shuffle/videos/{id}/copies` (`orders` from the preview, `lock_last`, `pinned_scene_ids`, `renumber`)
  checks each order (the source's scenes, the last and pinned ones kept, none repeated or the original) and makes one exact copy per order in one
  transaction (`duplicate.copy_video`; files of copies made before a failure are removed), named "… (xáo N)", with
  the scenes placed 1…N. When at least half the content scenes open their on-screen text with a list number ("1.",
  "2)", "3:", "4 -", "#5.", "Số 6:", "Cách 7.", "Món 8)", "Bước 9." — not "1.5 kg", "3-4 lần", "50 tuổi"),
  `renumber` writes that number, at the start of the on-screen text and of the voice text, as the scene's new place;
  a changed voice text no longer matches its narration's signature, so the next voice job or render makes it again.
  The copy's "Bình luận thêm" (`videos.extra_comments`, the detailed comment per dish) follow their scenes into the
  new order when there is one per content scene, or one fewer (the closing scene left out); their list numbers are
  rewritten with the scenes'. Comments after the last one that opens with a list number (a closing call to like and
  share) are not counted and stay at the end. Any other count keeps their order, with a warning
  ([decision](decisions/2026-11-27-shuffle-dish-comments.md),
  [closing comments](decisions/2026-11-29-shuffle-closing-comments.md)).
  The copy keeps `videos.shuffled_from_id` (the first video, for a copy of a copy), `videos.scene_order` (its order as
  the first video's scene ids, `scenes.source_scene_id`, migration 0096) and `videos.review_title` (the title it
  started with). `title_review` on the list and detail payloads is true while the title scene still says it;
  `DELETE /api/shuffle/videos/{id}/title-review` ("Bỏ qua") clears it. The detail's `shuffle` gives the source and
  the source or other copies with the same title. `POST /api/shuffle/videos/{id}/reshuffle` ("Xáo lại cảnh", only on
  a copy, locks the video) takes another order the same way, or `order` (its `previous_order`, for "Hoàn tác"); its
  dish comments move with the scenes there too.
- **Files:** every file endpoint (photos, previews, thumbnail, MP3, MP4) requires login; the MP4
  supports Range requests for seeking. Uploads are one file per request with api-side limits
  (photos JPG/PNG/WebP up to 15 MB and 24 megapixels; MP3 up to 20 MB, checked by its first bytes;
  scene clips up to 50 MB, see [Scene Video Clips](#scene-video-clips)).
  No path from a client ever reaches the renderer.

## Web App and Auth

- **Layout:** `web/` is Next.js 16 (App Router, TypeScript) with Ant Design (the orange of
  the app's icon, see the theme in [ux-guidelines.md](ux-guidelines.md#app-look)); `api/` is FastAPI with SQLAlchemy 2, psycopg 3, and Alembic. Each manages its own
  dependencies, like `worker/`.
- **One origin:** the web app calls the API through the Next.js rewrite `/api/*` → `API_URL`, so
  the session cookie is first-party and the API needs no CORS. `web/src/proxy.ts` redirects app
  pages to `/login` before rendering when there is no session cookie; the API validates the session
  on every request. Four pages need no session: `/login`, `/privacy`, the public privacy policy a
  Meta app needs to go Live, `/terms`, the public terms of service, and `/`, the public homepage a TikTok app review
  needs (exactly those paths; they call no API). A visitor with no session cookie sees the English landing page at
  `/`; one with the cookie goes on to `/videos` (the cookie only picks the page, the API still checks the session).
- **Who deletes what** ([ownership.py](../api/src/reels_api/ownership.py), part 4 of
  [docs/specs/per-user-settings-ownership](specs/per-user-settings-ownership/brief.md)): only the member who made a
  thing deletes it; anyone else gets 403 `not_owner` ("Chỉ người tạo … mới xoá được"), with no exception. Seeing,
  using and editing stay shared. It covers a video and its scenes (also MCP's `delete_scene`, `delete_layer` and
  `delete_sound`, which act only on the connected member's own videos), a topic group
  (`knowledge_topics.created_by_id`, migration 0068, backfilled from who last changed it, else who made its first
  video; a group still without one is deleted by nobody) and a plan idea (`topic_plan_items.created_by_id`, the same
  migration: who last changed it, else its group's maker), saved templates, affiliate products, Kho tư liệu items,
  music tracks, articles, sample videos, notes, render machines, and taking a post down (video or article: whoever
  posted it). A Page is stopped or removed only by its owner (`fanpages.owner_id`; one nobody owns is taken first).
  A video holding a teammate's post, note or queue place, a group holding a teammate's video, plan idea or product,
  and a 30-day plan whose replaced ideas include a teammate's are refused with 409 `holds_others_work`, naming what
  is theirs. Payloads carry `created_by_id` (a Page its `owner`), so the web shows "Xóa" only to the maker.
  Connections (TikTok, affiliate accounts, MCP) and a member's own defaults were already reachable only by them;
  the queue keeps its rule (the Page's owner or whoever added the video). Text box styles have no maker kept and stay
  shared.
- **Login:** email + password only. There is no self-signup. Google login is planned ([#54](https://github.com/tuananh219ln/Reels-Studio/issues/54)). The CLI
  `python -m reels_api create-user` creates the first user and is the
  recovery path: for an existing email it resets the password, re-enables the account, and signs out
  all its sessions.
- **Sessions:** an opaque random token in an `httpOnly`, `SameSite=Lax` cookie, `Secure` when
  `COOKIE_SECURE` is set (production). Postgres stores only
  its SHA-256 hash. Sessions last 30 days and slide on every request. They live in the database,
  not in a JWT, so disabling a user, setting a temporary password, changing a password, and "sign
  out of all devices" take effect immediately.
- **Users are disabled, never deleted,** and can be re-enabled. Nobody can disable themselves, and at
  least one active user always remains. Disabling locks all active user rows, so two people disabling
  each other at once cannot both succeed.
- **Temporary passwords** (set when adding a user, or by a teammate on a disabled account only:
  disable, set it, enable again) force a password change. The API itself blocks everything except
  `GET /api/me`, the password change, and logout until then.
- **Who did what to a member** (disable, enable, temporary password, never its value) is kept in
  `edit_logs` (`entity_type` `user`) and shown on the row ("Thao tác gần nhất", `last_action`).
  Disabling may hand the member's Pages (dropping their Shopee account),
  topic groups, plan ideas and templates to another active member (`POST /api/users/{id}/disable`
  with `transfer_to`), logged with what moved.
- **Who is on a video:** an open video page reports itself every 10 s with
  `POST /api/presence/videos/{id}` (`tab`, `editing`) and gets back the other members who have
  the video open, one entry per member (editing if any of their tabs is); it says
  `POST /api/presence/videos/{id}/leave` when it closes, and a page that stops reporting drops out
  after 30 s. It is information only: nothing is locked, and two members can still edit at once.
- **CSRF:** POST/PUT/PATCH/DELETE must carry an `Origin` listed in `ALLOWED_ORIGINS`.
- **Errors:** refusals return `{code, message}` with a Vietnamese message. A database outage returns
  503 `database_unavailable`. Login failures use one generic message, and "account disabled" is
  shown only after a correct password.

### "Có gì mới" (what's new)

Nobody writes a changelog ([decision](decisions/2026-11-26-whats-new.md)). The `deploy-web` job runs
[web/scripts/changelog.ts](../web/scripts/changelog.ts) before building: it reads the pull requests merged into
`main` from GitHub (the job's own token, `pull-requests: read`) and writes `web/public/changelog.json` (not in git),
deployed with the app. [web/src/lib/changelog.ts](../web/src/lib/changelog.ts) decides what goes in: a PR titled
`feat`, `fix` or `perf` (Conventional Commits) is a change for members, its title after the colon the headline and the
first paragraph of "Làm gì và vì sao" the detail (plain text, about 280 characters at most, none when it only leads into a
list); `chore`, `docs`, `test`, `ci`, `refactor` and untyped titles are left out. The newest 60 are kept. A failure to read
GitHub writes no file and the deploy goes on; with no file (development, E2E) the app shows nothing.

The web ([WhatsNew](../web/src/components/WhatsNew.tsx), beside the account in the menu's foot or the phone header)
reads `/changelog.json` (never cached, `_headers`) on load and every 5 minutes while the tab is visible. Changes merged
after the member's `changelog_seen_at` (or in the last 3 days when they have none) are new: the bell has a dot and the
"Có gì mới" window opens by itself once per page load. Closing it (`PUT /api/me/changelog-seen` with the newest change's
merge time; the mark never moves back) is kept on the account, so the member's other devices do not show it again. A
newer newest change than the one the tab loaded means a deploy went live after the page opened: a bar asks to reload.
The page `/whats-new` ("Có gì mới" in the menu, under Tài nguyên) lists every change kept; opening it marks the new ones
seen, and the window does not open by itself there ("Xem tất cả" in the window leads to it). Its "Hướng dẫn" is
`guides/whats-new.md`. Each change also lists the in-app guides its PR added or changed (`guides` in the file, from
`GET /pulls/{n}/files`): "Xem hướng dẫn" opens `/guides?guide=<slug>`, so a feature shipped with a guide links to it by itself.
Each change names who it was for (`author`: the PR's "Requested by" line, else the author's GitHub name read from
`GET /users/{login}`, else the login). "Tất cả hướng dẫn" reads the same file to mark the guides a change wrote in the
last 7 days ([decision](decisions/2026-11-26-whats-new-guides.md)). Likewise "Thử ngay" links the screens whose folder in `web/src/app/(app)/` the PR changed (none when more than two).
Changes are grouped by the deploy that brought them ("Cập nhật <time>"): the end of the first successful CI/CD run on
`main` started at or after the merge (`actions: read`), or the file's own time for the deploy running now. After the
web is live, [web/scripts/telegram-changelog.ts](../web/scripts/telegram-changelog.ts) posts this deploy's changes to the
team's Telegram group when the secrets are set. Assistants read the same list through the MCP tool `get_whats_new`
([changelog.py](../api/src/reels_api/changelog.py)), which fetches the web's `changelog.json` (`CHANGELOG_URL`, else next
to `MCP_PUBLIC_URL`); the api keeps no copy.

### Review gate

Nothing is scheduled or posted until a member approves the MP4 ([decision](decisions/2026-11-26-review-gate.md)).
[review.py](../api/src/reels_api/review.py) is the one service: `approve` (needs a finished, up-to-date render and no
`blocker` in `qc_report`; `warn` items need `acknowledge_qc`), `reject`, `restore`, `ensure_approved` and `after_render`.
The web calls it through `/api/review/{id}/approve|reject|restore` (and `/api/review/pending-count` for the menu's
badge), Muse through the MCP tools `get_pending_videos`, `approve_video` and `reject_video`, "Tự duyệt" directly.
`ensure_approved` is the first check after the MP4 checks in `routes_videos.publish`, `routes_instagram.publish`,
`routes_tiktok.publish`, `routes_youtube.upload` and `page_queue.problem` (so a Page's queue too); a post recorded by
hand is not gated. `jobs.run_job` asks `review.skip_reason` before `publish`, `tiktok_publish`, `ig_publish` and
`youtube_publish`, and fails the job with a `publish_skipped` event when the video is not approved for its current MP4.
When a render ends (`jobs.run_job`, `routes_render_nodes.done`), `review.after_render` puts the video back to
`pending_review` and withdraws the old plan: the Page-queue item, posts that never reached a platform, and a Facebook post
already scheduled there through an `unpublish` job. The video payload carries `review` (`status`, who and when,
`can_post`, `qc.items` with `level` `warn` or `blocker`), and each list row `review_status` and `review_label`.

**By group** ([decision](decisions/2026-11-26-per-group-qc.md)): `knowledge_topics.qc_config` ("QC & duyệt",
[qc_config.py](../api/src/reels_api/qc_config.py), migration 0136) sets whether `TITLE_EMPTY` applies
(`title_required`) and the yellow ranges of the script's length and scene count (`check_script`'s `total_range`,
`scene_range`, passed by `videos.run_checks`) and of the MP4's length; None is the app's defaults. A video's own
`no_title` ("Không dùng tiêu đề", `PATCH /api/videos/{id}` `no_title`; MCP `set_video_title`) also lifts `TITLE_EMPTY`.
The video payload carries `no_title` and `title_required`.

**"Video này được làm như thế nào" and "Lịch sử sửa"** ([routes_video_story.py](../api/src/reels_api/routes_video_story.py)):
`GET /api/video-story/{id}` answers how the video was made (maker, script source, each scene's voice and source,
music, times), one timeline of its jobs, `video_events` and edits, its edit history and a text to copy;
`POST /api/video-story/{id}/undo/{log_id}` ("Hoàn tác") puts an edit's old values back through `patch_video` /
`patch_scene` as a `restore` entry (`edit_log.RESTORING`), refusing with `409 edited_since` when a field changed again
since and `409 scene_gone` when its scene was deleted. The web reads it only when the card is opened.

### Private Telegram messages

The team's bot tells each member, in their own chat with it, only about their own work; the shared group only ever gets
team-wide news ([decision](decisions/2026-11-26-telegram-private.md)). [telegram.py](../api/src/reels_api/telegram.py)
does it all; without `TELEGRAM_BOT_TOKEN` nothing is collected or sent and Cài đặt › Thông báo Telegram says the bot is
off.

- **Linking:** `POST /api/telegram/link` ([routes_telegram.py](../api/src/reels_api/routes_telegram.py)) stores a
  one-time code (hashed, 30 minutes) on the member and answers `https://t.me/<bot>?start=<code>`; it also sets the bot's
  webhook (once per process) to the web's address (`config.web_url`: the first https origin of `ALLOWED_ORIGINS`) +
  `/api/telegram/webhook`, with a secret derived from the token. The bot's `/start <code>` links the private chat
  (`users.telegram_chat_id`, unique: a chat belongs to one member). `/stop`, "Ngắt kết nối" or a 403 from Telegram
  (the member blocked the bot) unlinks it. In a group the bot only answers `/chatid` (for setting up "Có gì mới").
- **What is told** is found by reading the database each round (`collect`), not by hooking every code path, and only
  what happened after the member linked and in the last 24 hours: a `review_requested` video event of a video they made
  that is still waiting (so "Tự duyệt" approvals are not told), a failed job they queued (not one tried again, not an
  article post `article_posts` retries by itself), a Fanpage (`check_error`, to its owner), TikTok or YouTube connection
  (`last_error`) that stopped working (told once each time it breaks: the notice is forgotten once it works again), and
  at 8:00 Vietnam time a reminder (their videos waiting for review, their Pages with fewer videos scheduled or queued than
  one day's posting times, their groups' 30-day plan ideas of today without a video). Each becomes a
  `telegram_notices` row whose key is unique per member; muted kinds (`users.telegram_muted`) are skipped.
- **Sending** (`deliver`): the worker, between jobs every 15 seconds (`telegram.run_round`), tries each unsent notice up
  to 3 times. A video waiting for review goes as the MP4 itself (up to 49 MB, else a text) with its QC summary and the
  buttons **Duyệt** / **Bỏ video** (callback `ap|rj:<video>:<first 16 characters of rendered_signature>`), or no
  buttons when a `blocker` stops approving. The webhook calls `review.approve` / `review.reject` with the channel
  `telegram`, as the member whose chat pressed it; `qc_not_acknowledged` answers with the warnings and a **Vẫn duyệt**
  button (`aq:`), and a button of an older MP4 does nothing. Approving does not schedule: that stays in the app.
- **Commands** ([telegram_commands.py](../api/src/reels_api/telegram_commands.py),
  [decision](decisions/2026-11-26-telegram-commands.md)): the same in the group and in a private chat, none calling an
  AI. `/cho_duyet`, `/hom_nay`, `/loi` are about the member's own work: the member is found by `from.id` (a private
  chat's id is the account's id, so `users.telegram_chat_id`), the answer goes to their private chat, and a group only
  hears "📩 Đã gửi riêng cho …". `/tong_quan` (numbers only), `/moi` (`changelog.read`) and `/huongdan <words>` (the
  in-app guides, every word in the title or text) answer where asked. The menu is set with `setMyCommands` together
  with the webhook. After **Duyệt** the bot offers a `qa:<video>:<page>` button per Page of the member posting the
  video's group (`routes_queue.add`, as the web's "Thêm vào hàng chờ") with the time the queue would give now
  (`page_queue.next_slot`), and, for a video with a plan idea, a `qp:<video>:<page>` button that posts at the idea's
  time ([decision](decisions/2026-11-27-queue-respects-plan.md)); after **Bỏ** it asks why with a forced reply
  marked `(#v<id>)`, and the answer goes into that rejection's `video_events.payload.reason`. At 21:00 Vietnam time the
  worker posts the day's summary to `TELEGRAM_CHAT_ID` (once a day, `app_settings.telegram_group_summary`).
- **Shopee links** ([telegram_links.py](../api/src/reels_api/telegram_links.py),
  [decision](decisions/2026-11-28-telegram-links.md)): a private message holding Shopee addresses (`shopee.is_shopee_link`,
  at most 50, not a command) from a linked member adds them as that member's products through the web's own
  `routes_affiliate._from_links`, in the group named on the first line (accents ignored) or the member's only one the
  member may add products to; with several and none named the bot lists them and adds nothing. No Shopee call is made;
  the worker reads a product's details only when a Shopee account has an App ID. A group's message with links is ignored.
- **Muse** sends a member a private message with the MCP tool `send_telegram` (write scope), to the member of the
  connection only.

### Strategy and beats

`videos.strategy` and `videos.beats` ([strategy.py](../api/src/reels_api/strategy.py), [decision](decisions/2026-11-26-strategy-beats.md))
are written by Muse (MCP `set_video_strategy`, which never touches the scenes) and edited on the video page
(`PUT /api/strategy/{id}`, [routes_strategy.py](../api/src/reels_api/routes_strategy.py); `GET /api/strategy/catalog` lists the
content and beat types). The page's save copies a changed beat text to the first scene the beat names through
`routes_videos.patch_scene`, so the MP4 is outdated until it is rendered again. The video payload carries `strategy` and
`beats`; each `review.qc.items` entry may carry the `beat` it belongs to, and a beat with no scene is a `BEAT_WITHOUT_SCENE`
warning. Each save is a `strategy_saved` row of `video_events`.

### "MP4 tải lên" (a finished MP4)

A video of mode `upload` is a finished MP4 sent in whole, with no scenes; it is posted as it is unless a member adds
words or music ([decision](decisions/2026-11-26-upload-mp4.md), [text and music](decisions/2026-11-30-upload-text-music.md)). [upload_mp4.py](../api/src/reels_api/upload_mp4.py) checks the file with
ffprobe (hard: not an MP4, codec not H.264/HEVC, short side under 540 px, 3–90 s, 200 MB; soft: HEVC, not 9:16 or
1080×1920, outside 15–60 s, no audio, stored as the MP4's QC `warn` checks), stores it as `mp4_key`, cuts a thumbnail at
`thumbnail_at_s`, and links the plan idea (`plan_item_taken` unless `replace_existing`). Routes
([routes_video_upload.py](../api/src/reels_api/routes_video_upload.py)): `POST /api/videos/upload` (multipart),
`POST /api/videos/upload-from-url` (a link or a Google Drive share, downloaded in the request) and
`PUT /api/videos/{id}/source-mp4` (replace, not once posted; the video goes back to review). Errors: `invalid_media`,
`file_too_large`, `source_url_unreachable`, `plan_item_not_found`, `plan_item_taken`, `already_posted`, `not_upload`. The
`Nhân bản` and the `mode` switch refuse an upload with `upload_video`, and so does the render route while there is
nothing to export. `render_signature` of an upload is its file's SHA-256, with its texts (and their style) and music once
there are any, so the review gate and every `mp4_outdated` check work unchanged; `review.qc_report` of an upload warns
on the file's soft findings and banned words instead of reading scenes. The MCP tools `upload_finished_video`,
`replace_finished_video` and `schedule_video_at` are in [chatgpt.md](chatgpt.md). The web: "Import MP4"
([ImportMp4Modal](../web/src/components/video/ImportMp4Modal.tsx)) on the Video page and on each plan idea without a
video, a "Kiểu video" filter, and a video page with the player ([UploadedMp4](../web/src/components/video/UploadedMp4.tsx))
instead of the scenes and no "Thiết lập" tab.

**Words and music.** `PUT /api/videos/{id}/mp4-texts` keeps up to 10 texts (`text`, `position` `top`/`middle`/`bottom`,
`start`, `end`, and `x`, `y` where a box was dragged) in `source_mp4`. They are drawn as a title scene's: the video's title
look, size, case and font (`videos.options`, so the signature covers them once there is a text).
`POST /api/videos/{id}/mp4-text-preview` draws one box for the page, which lays it over the sent file
(`GET /api/videos/{id}/source.mp4`); the music is the video's own (`music_key`,
`music_volume`, `music_start`, the same routes as any video). "Xuất video" is the render route: the render job
(`jobs.run_upload_export`, always on the worker, never a render machine) makes the MP4 from the sent file with
[reels_render.finish](../worker/src/reels_render/finish.py) (text boxes on the template's places scaled to the video's
size; the picture copied when there is no text; the video's own sound kept with the music under it), or points `mp4_key`
back at the sent file when both are gone. The sent file is never deleted while the video has it. A finished export resets
the review like a render; `auto_approve` skips uploads. An unexported change is the QC blocker `RENDER_OUTDATED`.

### Tự duyệt

`users.auto_approve` (migration 0083) is a member's own switch. When a render job ends (`jobs.run_job` for the worker,
`routes_render_nodes.done` for a render machine), `auto_approve.settle` approves the maker's video (`review.approve`, via
`auto`) and posts it with the same `routes_videos.publish` the "Duyệt" button calls, when the plan gives a future time, the maker has a Page for the
group, the script checks have no warning and the MP4's QC passed; otherwise it only records why. Both outcomes are
rows of `auto_approvals`, which the MCP tool "Xem kết quả tự duyệt" lists for Muse to relay on WhatsApp. Never raises
into the job. See [the decision](decisions/2026-11-13-auto-approve.md).

### TikTok at the Facebook slot

`jobs.queue_tiktok_posts` (worker round, once a minute) sends a video whose Facebook post is scheduled or out and whose
slot has passed (within 24 hours) to TikTok, through the same `tiktok_publish` job as the manual card, when its Page
has an active TikTok account of its owner. `fanpages.tiktok_auto_mode` (migration 0084) says draft (default) or direct.
See [the decision](decisions/2026-11-13-tiktok-auto-post.md). When TikTok refuses a draft because the account's inbox
is full (`spam_risk_too_many_pending_share`, about 5 drafts waiting), the job fails with `tiktok.INBOX_FULL`, which tells
the member (privately, through the usual Telegram failure notice) to post or delete the waiting drafts in TikTok's app
and press "Thử lại"; the sweep then sends that account no draft for 24 hours, or until a draft of it gets through
([decision](decisions/2026-11-28-tiktok-inbox-full.md)). Direct posts are not paused.

The job stops once a draft reaches the inbox. `POST /api/tiktok/posts/{id}/check` ("Kiểm tra TikTok", the member who
sent the post) reads its status once, in the request, and answers `state` (`inbox`, `posted`, `failed`, `processing`,
`unknown`), `message` and the video. Only `failed` changes anything: the post becomes `cancelled` with `published_at`
kept, which the sweep counts as already sent, so only a member sends it again
([decision](decisions/2026-11-29-tiktok-draft-check.md)). "Gửi lại" on a draft is the usual publish endpoint.

### Instagram at the Facebook slot

`jobs.queue_instagram_auto_posts` (worker round, once a minute, next to the TikTok one) does the same for Instagram when
the Page's owner turned `fanpages.instagram_auto` on (migration 0117, off for every Page; only a Page with a linked
Instagram account can be switched on): a video whose scheduled Facebook post is scheduled or out and whose slot passed
(within 24 hours) gets an `instagram` post and an `ig_publish` job, so Instagram follows Facebook by about a minute. An
"Đăng ngay" post has no slot and never triggers it. A video with any Instagram post but a cancelled one is skipped, a
failed one too, so a repeating error is not retried every minute ("Thử lại" is the member's). No length filter. See
[the decision](decisions/2026-11-22-instagram-auto-post.md).

### YouTube at the Facebook slot

`jobs.queue_youtube_auto_posts` (worker round, once a minute, after the Instagram one) uploads a video to the Page's
YouTube channel (`fanpages.youtube_channel_id`) when its owner turned `fanpages.youtube_auto` on (migration 0118, off
for every Page; only a Page with a channel of its owner that is still connected can be switched on): a video whose
scheduled Facebook post is scheduled or out and whose slot passed (within 24 hours) gets a `youtube` post and a
`youtube_publish` job, the same private upload as the "Tải lên YouTube" card; the member makes it public in YouTube
Studio. An "Đăng ngay" post has no slot and never triggers it. A video with any YouTube post but a cancelled one on that
channel is skipped, a failed one too ("Thử lại" is the member's). A channel whose connection ran out is skipped without
a job (the Page shows "Kênh YouTube mất kết nối"); a slot missed that way is not made up after 24 hours. One job at a
time per video, so YouTube can follow TikTok and Instagram by a few minutes. See
[the decision](decisions/2026-11-22-youtube-auto-post.md).

**Description and tags** ([youtube_meta.py](../api/src/reels_api/youtube_meta.py), `knowledge_topics.youtube_meta`,
migration 0126): every YouTube upload, automatic or "Tải lên YouTube", builds its description when the session is
opened: the caption without its trailing hashtags, the group's Subscribe line (`{channel}` the channel's name), its
disclaimer and its YouTube hashtags (at most 15 written), a blank line between each; a caption too long for the 5000
characters is shortened, not the blocks after it. The tags are the group's YouTube hashtags then its keywords (the
keywords are never written in the description), cut to 500 characters. A group with nothing set uploads the caption
and the video's own hashtags. "Bài đăng" offers the same text to copy for YouTube. A resumed session keeps the body it
was opened with. Set on Kho kiến thức › Cài đặt nhóm › Đăng YouTube, or through MCP `get_youtube_meta` /
`update_youtube_meta`. See [the decision](decisions/2026-11-25-youtube-description.md).

### ChatGPT and Claude MCP connection

The optional private MCP endpoint uses member-authorized OAuth delegation, stateless Streamable
HTTP, and the official MCP Python SDK. The web forwards its two exact `.well-known` discovery
paths; `/api/mcp` stays behind the same origin as browser consent. Its bearer credentials do not
work on the normal cookie API, and cookies alone never authenticate MCP. Only the four exact
server protocol POST paths bypass Origin checks; browser consent and revocation keep them.

`mcp_clients` stores registered clients with their allowed callbacks (ChatGPT's, Claude's hosted
one, or Claude Code's or Gemini CLI's loopback one, space-separated); `mcp_authorizations` holds short-lived
session-bound consent tickets and single-use PKCE codes, each with the exact callback it returns to; `mcp_connections` holds scopes,
resource binding, hashed rotating credentials and expiration (30 days after the grant or the last
successful refresh, sliding). Session foreign keys cascade when
the underlying browser login is revoked. Token validation also checks the user's active and
password-change state on every request and tool call.

The tools call the existing video handlers directly, with the authenticated member, storage and
database session. They do not call the HTTP API with manufactured cookies or duplicate business
rules: the product-video tools reuse "Tự viết" video creation, the scene's media-from-link
download, scene creation and the affiliate product list and attachment. Long work still queues
the existing script/render jobs. No publishing, deletion, secret
or account-management tools are exposed. Setup, boundaries and verification: [chatgpt.md](chatgpt.md).

### Sensitive Data

- API keys (Anthropic, Pixabay, Pexels, ElevenLabs, Gemini) live only in environment variables. They are never
  committed or stored in the database.
- Facebook Page tokens are pasted on `/fanpages`, by the owner's decision, checked with Facebook,
  and stored in `fanpages` encrypted with a key generated in the storage folder
  ([fanpages.py](../api/src/reels_api/fanpages.py)), so a database dump alone does not
  reveal them. No response ever carries one, only its last four characters. Any member can replace
  one. Losing the key file only means pasting the tokens again.
- Passwords are stored hashed.
- The only personal data is team members' emails.

## Shared action read models

Lists and compact action drawers reuse the existing mutation endpoints; handlers still enqueue long
work and never make a provider call for a shared action. `GET /api/posts/{id}` returns the same
post read model as the posts list, for a Page's content drawer. `GET /api/affiliate-products/{id}`
returns one product read model for compact product controls. Both require the normal member session.
Post payloads (reel and article) include `fanpage_owner_id` alongside `created_by_id`, allowing the
web to expose take-down to the author or the Page owner as `ensure_can_take_down` already permits.
The jobs list includes `can_cancel` for queued jobs or a running job whose `node_stage` is `ready`.
Video list extras read queue membership in one batch for the whole list and expose `queue`
(`id`, `fanpage`, `error`, else null). `suggested_post_at` is computed from the linked plan idea
and its group in the same batch; no start date means no quick-approval button. Video detail carries
the same summaries. No schema change.
