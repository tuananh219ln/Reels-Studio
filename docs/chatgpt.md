# ChatGPT and Claude connection

Members can use ChatGPT, Claude (web, Desktop, mobile), Claude Code, Gemini CLI, Antigravity (`agy`) or Muse (Meta's assistant) to search and read the shared
video library, edit a scene's text, voice text and clip part, edit caption/hashtags/pinned comment,
create a video with a script job or from a script the assistant writes itself, give a scene a photo
or clip from a link, attach approved affiliate products, and request a render.
The API uses the official MCP Python SDK with stateless Streamable HTTP and JSON responses.
There is no additional AI call in the MCP layer: the assistant calls tools, and Reels Studio's existing
worker performs the queued jobs with the team's configured services and their normal costs.

The assistant runs on the member's own plan (ChatGPT, or a Claude Pro/Max plan): each member connects
their own account, and nothing in Reels Studio uses a member's subscription for anyone else.

## Writing scripts on the member's Claude plan, not the team's API key

Where the script is written decides who pays, and the video page says which one wrote it:

| Started from | Written by | Cost | Video page shows |
| --- | --- | --- | --- |
| "Tạo video" in the app (or `create_video` over MCP) | The team's AI service, a script job | API key on Cài đặt › AI và nguồn tư liệu | "Kịch bản viết bởi Claude · <model>" (provider and model of the job) |
| A chat in an assistant connected here (ChatGPT, Claude, Claude Code, Gemini CLI, Antigravity, Muse) | The member's own assistant | The member's own plan, nothing to the team | "Kịch bản viết bởi <assistant> của thành viên qua kết nối MCP", e.g. "Muse của thành viên…" ("Trợ lý AI" for videos made before 2026-11-08) |

A topic group's video is written with the group's own prompt either way:

1. `get_script_prompt` (read) returns the exact prompt a script job would send for that topic and group, built by
   the job's own `jobs.script_prompt`: the group's "Prompt viết kịch bản", its banned words and photo hint, and
   the fixed JSON output format ([content.md](content.md)). Its options match "Tạo video":
   - `plan_item_id`: a 30-day plan idea, listed by `list_plan_ideas` (ideas with no video yet): its pain group,
     pain and hook fill the prompt, its topic is used when none is given, and the new video is linked to it. An
     idea of another group or one that already has a video is refused.
   - `ai_effects` ("AI gợi ý hiệu ứng"): the prompt asks for each scene's effects, and they are put on as after a
     job, values outside the presets left out.
   - `video_mode` `single` ("Video xuyên suốt") adds its rules, `slides` does not; left out, it is the group's
     "Kiểu video" (`alternate`: odd Vietnam days `single`, even days `slides`). The answer's `video_mode` is the
     mode resolved, which the assistant passes on to the next call.

   Groups without a script prompt are refused, as in the app.
2. The assistant writes the JSON itself, self safety review included.
3. `create_video_from_group_prompt`, called with the same options, reads it with the script job's own parser and saves it as the job would: five
   titles, scenes with voice, photo keywords and image prompts, caption, hashtags, pinned comment, self review and
   music ideas; then the team's "Mẫu dựng", the Shopee suggestions and "Tự tìm ảnh" follow as after a job. JSON the
   parser cannot read is refused with the reason, for the assistant to fix. The video is marked
   `videos.written_via = "assistant"` (migration 0056) and `videos.assistant_app` names the assistant of the
   connection (migration 0059, from the client's registered callback, `mcp_auth.app_of`); the lists tag it
   "<assistant> (MCP)".

The server's instructions make this the default; `create_video` (the team's API) is used only when the member asks
for it. `create_video_from_script` (below) is also marked as written by the member's Claude.

## Product videos with Claude

The tools give the assistant what it needs to make an affiliate product video without the team's AI
service:

Build PC parts: `get_product_specs`, `set_product_specs` (specs looked up on the maker's page, kept as `mcp`; mm and
W figures need `source_url`), `check_buildpc_compat`, and `list_affiliate_products(buildpc_config_id=…)`.

1. `list_affiliate_products` finds the team's Shopee/TikTok Shop products (name, price, commission,
   photo and links), approved ones by default and only those the member added (`whose="all"` adds
   teammates', each row saying `created_by` and `mine`); `video_id` puts the products of the video's topic
   group first. A Page takes only its owner's products
   ([decision](decisions/2026-11-30-product-owner-per-page.md)): attaching, queueing or posting a teammate's on it is
   refused (`product_owner_mismatch`). "Do the next N": `todo="video"` or `todo="photo"` lists only the member's own
   ready products with none of that kind yet, highest commission first, each with the sheet's `hook`, `benefits` and
   `note` ([decision](decisions/2026-11-30-content-from-products.md)). For a photo post, `create_product_article`
   drafts it from the product (no AI cost; an empty caption is the assistant's to write with `update_article`, then
   `add_article_composite`), and `set_article_products` changes an article's products.
   Shopee's "Custom Link" by Excel has three tools ([guide](../api/src/reels_api/guides/custom-link.md)):
   `list_custom_link_products` (a group's approved products the member added that still lack an affiliate
   link: the product pages and the `sub_id1` code of the Page the orders are measured to; `fanpage_id` when the
   group has several Pages), `preview_custom_link_import` (the pasted result file of Shopee, row by row, nothing
   written) and `import_custom_link_result` (writes the links, replacing the saved ones of the member's own
   products; teammates' stay). The assistant does not call Shopee: the member uploads the file there.
2. `create_video_from_script` makes a "Tự viết" video from a script the assistant writes. No script job and no
   call to the team's AI service, so it costs the team nothing. The group is `knowledge_topic_id` or
   `group_name`. The scenes come either as `title_scene` and `scenes` (each `{text, read, keywords}`) or as one
   `script` in the format of [content.md](content.md#self-written-scripts) (its first block the title scene,
   unless `topic` gives the title). At most 12 content scenes: more are refused and nothing is made.
   `source_note` (a file name or a source video's link) and `plan_item_id` are optional, as is `video_mode`
   (`slides` or `single`): left out, the group's "Kiểu video" decides, as for every new video. The answer adds
   `video_id`, `url`, `scene_count`, `estimated_seconds` and `script_warnings`. A raw transcript is processed
   by the assistant itself (corrections, scenes, on-screen text, keywords) before this call.
   `update_scene` addresses a scene by `scene_id`, or by `video_id` and `scene_index` (0 the title scene), writes
   only the fields sent, and takes `image_url` to set the scene's photo or clip from a link.
3. `set_scene_media_from_link` gives a scene a TikTok clip, a video file's link or a photo's link, like
   pasting a link on the video page (same downloads, limits and refusals of local addresses). A clip's
   part is chosen with `update_scene`'s `video_start` and `video_speed` (and `video_sound`, "Tiếng gốc": the
   clip's own sound in the MP4); `add_scene` adds a scene.
   A member's own footage is uploaded on the video page: MCP does not carry files.
4. `set_video_products` attaches approved products (Shopee on a Facebook video, TikTok Shop on its
   TikTok version), whose links go in the pinned comment. Its answer says, per product, who added it and,
   once the video is live, whose commission its link earns on each Page; `commission_warnings` lists every
   place it is not the member's own, so the assistant tells them. The server's instructions ask it to prefer
   the member's own products.
5. `set_scene_motion` turns a scene into a "Cảnh động": the assistant writes HTML + GSAP (a price that pops,
   the product photo flying in) and the worker renders it with HyperFrames into the scene's clip
   ([architecture.md](architecture.md#motion-scenes-hyperframes)). The scene's photo at that moment is available as
   `assets/photo.*`, so attach a transparent product photo first. No cost to the team's AI service.
6. `set_title_motion` builds the title scene's "Tiêu đề động" from the scenes below it, and `set_title_style` switches the
   title between Cổ điển and Động, and `sync_title_sfx` re-places the title's ting, one per slot ([architecture.md](architecture.md#motion-scenes-hyperframes)). No cost to the team's AI service.
6. `render_video` queues the render; narration may use ElevenLabs.

## The media library

Members fill "Kho tư liệu" (`/media`) by dragging whole folders of their own footage and product photos, or by
searching the product on Google Ảnh / TikTok from the page and pasting the links back. The assistant reads it with
`list_media` (by folder, kind, tags such as `xoay-co,sofa` (every one) or a search over names, folders and tags; each item with its tags), **looks at the items** with `view_media` before choosing, adds links the
member gives with `add_media_from_links` (up to 10, with `folder` and `tags`; a link to one Google Drive file shared "anyone with the link" works too, a folder does not; a failed link comes back in `failed` with a `reason`: `not_public`, `expired_or_unreachable`, `too_large`, `not_media`, `blocked_host` or `invalid_link`, so the assistant resends only that link, at most twice, then asks the member; MCP still carries no files, [decision](decisions/2026-11-24-media-links-drive.md)), and puts an item in a scene with `set_scene_media_from_library` (a copy).
`cut_clip_to_library` cuts the part a scene needs out of a library clip into a new item (no sound, folder, tags
required, the clip's source link kept; the clip stays), so the library keeps only cut parts, attached afterwards with
`video_start` 0; `delete_media` deletes an item the member added, only when they ask (a scene keeps its own copy).

## Editing like the studio, and checking the result

The assistant edits with the studio's own handlers, presets and locks (nothing the web page cannot do):

- `list_edit_options` reads the presets it may use: transitions, colour presets, music levels, layer styles,
  sizes, entrance effects, stickers, sound effects and their volumes, the team's music library, and
  `video_options`: what each setting of the video's "Thiết lập" tab accepts (`video_options.choices()`, built
  from the same lists the tab's save checks).
- `set_video_options` changes a video's "Thiết lập" settings (voice, reading speed and volume, pause after the
  narration, ducking, transition, motion, zoom, text box and title looks, captions, text sizes, the scenes' text position and the title's, `title_text_position`, which moves only the title box up or
  down; `reset_text_position` and `reset_title_text_position` put each back where the template has it).
  Only the arguments sent change; it goes through the same `PATCH /videos/{id}` handler and `video_options.clean`
  as the tab, so one wrong value saves nothing. A voice id is checked for its form only (a bare ElevenLabs id,
  `vieneu:<id>` or `gemini:<voice>` or `google:<voice name>`), as on the web; a voice that does not exist fails when the narration is made. It makes no
  narration and never touches the member's defaults or another video. It returns the video's whole `options`.
- `set_scene_effects` (transition, colour, music level, "Tự khớp lời đọc"; `default` goes back to the video's),
  `reorder_scenes`, `split_scene`, `delete_scene` (content scenes only).
- **"Mẫu dựng"** (part 5 of [docs/specs/per-user-settings-ownership](specs/per-user-settings-ownership/brief.md)):
  `list_templates` (read) lists the app's own template, the member's own and those a topic group holds, each with
  its scope (`app`, `personal`, `group`), its groups (and whether it is a group's default), its transitions, whether
  it adds a sound to every scene and an end line, and `video_mode` (always null: a template fits either kind);
  `apply_template_to_video` (write) puts one on a video through the same `POST /api/edit-templates/apply` as "Tự
  dựng": it is the template chosen on the video, it replaces the one the video wore (its sounds and end layers are
  taken off first), and its end line never goes on the script's call-to-action scene; `save_video_as_template`
  (write) saves a video's look as a new template of the member's own, under a name that must not be taken (a taken
  one is refused and the old template stays). No tool deletes or edits a template. Which template to pick or save
  is the assistant's call, by the rules in the tools' descriptions (the video's group's first, then the member's own;
  save only from a rendered video that passed the frame checks; name every template used or made in its report).
- Deleting through MCP (`delete_scene`, `delete_layer`, `delete_sound`) works only on the connected member's own
  videos (part 4, [architecture.md](architecture.md#web-app-and-auth)).
- `add_layer`, `update_layer`, `delete_layer` for text and sticker layers and half-frame photos on a "Video xuyên suốt" (`kind` "photo": the scene's own photo across the frame under the text; `start`, `seconds` and the `inset_*` layout fields change, `y` and `height` only on the square an older one or the last scene's is); `add_sound`, `delete_sound`;
  `set_audio` for the music from the library, its volume and the narration on or off. A track claimed on YouTube
  (`claimed_on_youtube` in `list_edit_options`) is refused for every video.
- **A YouTube claim**: `note_youtube_claim` notes a Content ID claim the member found in YouTube Studio on a video (the
  app cannot read Content ID), or clears it with `cleared`; the video's YouTube row shows "Bị chặn" meanwhile. Only a
  note: nothing goes to YouTube ([decision](decisions/2026-11-26-youtube-claimed-music.md)).
- **Looking at its work**, like AIEV's "every frame verified": `view_scene` returns the scene's preview frame (the
  photo or the clip's first frame with the scene's text placed as the render places it), and
  `view_render_frames` returns up to eight frames of the rendered MP4 at the seconds it picks, both at 540×960.
- **Finding a photo for each scene**: `search_stock_photos` searches Pexels, Pixabay or Openverse (free for
  commercial use, no watermark) like "Tìm ảnh" and returns up to six numbered previews to look at, and
  `use_stock_photo` stores the one chosen (only a result of that same search). The server's instructions say to try
  these first, to search the web only when the member asks or the libraries have nothing, preferring Creative Commons
  photos, attached with `set_scene_media_from_link`, and to stop and tell the member at a CAPTCHA.
- **Filling scenes with footage, no links and no LLM of the team's** ([footage_tools.py](../api/src/reels_api/footage_tools.py)):
  `list_scenes_missing_media` lists the member's scenes with no photo or clip (and, with `upgrade_photos`, those
  holding only an automatic photo) with their text, voice and keywords; `find_scene_footage` searches YouTube, Pexels
  or Pixabay for a keyword, downloads up to two unused clips into a one-hour cache of the api host and returns their
  source links with one 9:16 frame per possible window (0–5, each as long as the scene's narration needs); the
  assistant looks and `use_scene_footage` cuts the chosen window into a silent clip with its source link and the
  "check again" mark, like the automatic job. A candidate fits only its own scene; a "Video xuyên suốt" content scene
  takes photos, not clips. It never renders or posts. The ready-to-paste routine for an always-on assistant is in
  [muse-footage.md](muse-footage.md).
- **Cleaning a photo or clip**: `view_scene_photo` returns the photo as stored with its size (and the writing "Tìm
  chữ/logo tự động" found); `edit_scene_image` queues "Sửa ảnh" (`lama`, free, or `cloudflare` with boxes; `gemini`
  with words, paid), `restore_scene_image` brings back the original, and `set_scene_clip_blur` blurs boxes on a clip.
  A stock site's watermarked preview is dropped for another photo, never erased.

- **The clip flow** (owner, 2026-11-15, [decisions/2026-11-15-mcp-clip-flow.md](decisions/2026-11-15-mcp-clip-flow.md)):
  `view_clip_frames` returns one grid of 2–12 frames (9:16, as the render crops them, each labelled with its second)
  of a library clip or of a scene's clip over the stretch the scene uses, so a whole stretch is checked before it is
  used, not only its first frame; `attach_scene_clip` puts a library clip on a scene from `video_start`, blurs the
  boxes given, keeps the scene's length (the web sets a clip scene to the clip's length, 10 s at most, which turned a
  fixed-length title into 10 s) and answers with the scene's first frame. `update_scene` takes `text_position`
  ([x, y] in the 1080×1920 frame; the render keeps the box in the video's safe zone, the title moves only up and down;
  `set_video_options` also takes `layout_profile`, `logo_position`, `logo_size` and `reset_logo`) and
  `reset_text_position`, and a content scene's "Khung ảnh": `image_fit` ("auto", "cover", "square", "whole"),
  `image_crop_offset` (0–1 along the photo's longer side) and `reset_image_crop_offset`.
- **A blurred patch is covered**: `set_scene_clip_blur` and `attach_scene_clip` move the scene's text box onto the
  centre of the largest box, then work out, with the render core's own box (`frames.text_box`), what of the patches
  the box leaves showing and add cover stickers there (the kitchen set and Trái tim, Ngôi sao, Dấu tích, the smallest
  size that spans the strip, two side by side when even 340 px does not, at most two a scene, to the end of the scene
  with no entrance; drawing the blur again replaces them). A scene with no text is left alone (the Threads pages'
  cards); the title takes no layers, so what still shows there is only reported (`cover` in the answer). `move_text`
  false turns this off.
- **Comment-reading cards** (2026-11-15, [decisions/2026-11-15-threads-card-reveal-voice.md](decisions/2026-11-15-threads-card-reveal-voice.md)):
  `set_scene_card` lays a screenshot card (a library photo or a photo link) whole over the scene's clip or photo,
  centred and hung from `top` (`width` 50–100% of the frame), and answers with the card's pixel size;
  `set_card_reveal` shows it part by part (`[{cut_y, text}]`, the last without `cut_y`; `[]` turns it off), each part
  coming in as the narration reaches its words, the scene's narration becoming the parts' words. `update_scene` takes
  `voice_id`, the scene's own voice ("" back to the video's): only that scene is read again. A different background
  per card is a clip per scene with the `cut` transition.
- **"Không dùng cảnh có người"** (`knowledge_topics.no_people`, migration 0090, a switch on the group's "Cài đặt nhóm",
  logged in its history; on for "Ăn Lành Sống Khỏe" only): every video carries its group's `no_people`, and the
  instructions say that with it on, no photo or clip stretch shows a face, a body or someone talking to the camera;
  hands at work are fine. Finding people automatically is a later change.
- **Edit tools answer compactly**: the video's state and each scene in a line or two (text, seconds, media, clip start
  and blur, layer and sound ids, warnings), about a tenth of `get_video`, which still answers in full; making a video
  (`create_video*`) still answers in full. An assistant that read the caption or hashtags back from `update_video`
  reads them with `get_video`.
- **Music from a link**: `add_music_from_link` stores an MP3 from a direct link (20 MB at most, as an upload) in the
  music library with its mood, topics ("chung" by default) and a licence note, which is required; TikTok and YouTube
  links are refused, as their sound is someone's work that Facebook mutes or blocks. The track is then put on a video
  with `set_audio`'s `music_track_id`.
- **A scene's voice from a link**: `upload_scene_voice` takes a scene and a direct MP3 link (a Google Drive
  `uc?export=download&id=…` link works, a `/file/d/…/view` page does not) and makes it the scene's narration, as
  "Tải giọng lên" on the web: the voice text stays for the captions, the scene follows the file's length, and voice
  jobs and renders never pay a voice service for it. Only the video's maker may. `list_topic_groups` gives each
  group's `voice_id`, `voice_backup_id` and `voice_format` ("Giọng đọc theo vai"), which a build follows per role.

The server's instructions hold the team's quality bar: a strong hook in the first two seconds, one idea per scene,
short on-screen text, a clear call to buy; fix every blocking item and warning, look at every scene before
rendering, read the MP4's automatic QC (`mp4.qc`, see [architecture.md](architecture.md#render-qc)) and fix every
failed check, look at the MP4's frames after it, and say the video is done only once it has, listing what it checked.

## Enable and connect

1. Deploy the PR through the normal CI process; migration `0021` creates the OAuth tables.
2. The owner sets `MCP_PUBLIC_URL=https://<web-domain>/api/mcp` on the **api** application.
   The origin must already be in `ALLOWED_ORIGINS`. Leave the variable empty to disable MCP.
   Use the public **web** domain, not the backend domain: browser login, consent and MCP discovery
   use the same origin. HTTPS is required except on localhost/127.0.0.1 for development.
3. Sign in to Reels Studio and open **Cài đặt → Kết nối MCP** (`/settings/mcp`; the old `/chatgpt` sends there). Copy the
   server URL.
4. Add it to the assistant:
   - **ChatGPT:** in the apps/plugins settings, add a custom MCP server with that URL and choose
     **OAuth**. The workspace owner may need to allow custom connections.
   - **Claude (web, Desktop):** Settings › Connectors › add a custom connector with that URL.
   - **Claude Code:** `claude mcp add --transport http reels-studio <URL>`, then `/mcp` to sign in.
   - **Gemini CLI:** `gemini mcp add --scope user --transport http reels-studio <URL>`, then `/mcp auth reels-studio` to sign in.
   - **Gemini CLI:** `gemini mcp add --transport http reels-studio <URL>`, then `/mcp auth reels-studio` to sign in. Google moved the Google AI Pro / free sign-in from Gemini CLI to Antigravity (2026-06-18), so a member on those plans uses `agy`.
   - **Antigravity CLI (`agy`):** add `{"mcpServers":{"reels-studio":{"serverUrl":"<URL>"}}}` to `~/.gemini/config/mcp_config.json` (the field is `serverUrl`), run `agy`, `/mcp`, choose reels-studio. It registers itself (DCR) with its hosted callback.

   This server supports dynamic client registration (DCR), public clients and S256 PKCE; it does not
   support CIMD or a client secret, so Claude falls back to DCR.
5. Connect and sign in to Reels Studio if asked: **Đăng nhập Reels Studio** opens the login in the same
   tab (`/login?next=...`), and once signed in (and any required password change done) it comes back to
   the authorization request by itself. The login and password pages follow `next` only to
   `/api/mcp/oauth/authorize?...`, never elsewhere. **Tôi đã đăng nhập, tiếp tục** remains for a member who
   signed in another way. The consent screen is the authorize response itself (server-rendered, no script):
   it names your account, the app, the callback's host and the requested access. It used to be a hop to
   the web page `/chatgpt#ticket=...`, where the consent never showed in production, so nothing now
   stands between the request and the screen. **Kết nối MCP** only lists and revokes
   connections; opening it by hand never asks for consent.
6. Choose **Cho phép kết nối**. The answer is a short page that sends the browser on to the app's callback (a
   refresh, and a link to click if it does not). **No OAuth step answers with an HTTP redirect**: in production
   the web app runs on Cloudflare through OpenNext, whose `/api` proxy fetches the API and follows redirects
   itself, so a 303 was followed server-side (the member saw Claude's "Page not found" on
   `/api/mcp/oauth/consent`, and earlier `/chatgpt` with no ticket on `/authorize`). CI's E2E runs `next start`,
   which does not follow them, so it cannot catch this; `test_mcp.py` asserts the pages instead.
   The app receives OAuth credentials, never the member's password, Reels Studio cookie, AI API keys, or
   Facebook tokens.
7. Select the connection in a ChatGPT conversation and ask it to use Reels Studio.

ChatGPT UI labels and account availability may vary. The setup follows OpenAI's
[custom MCP connection](https://developers.openai.com/api/docs/guides/custom-mcp-server) and
[authentication](https://developers.openai.com/plugins/build/auth) documentation. Issuer
identification is enabled, so ChatGPT's redirect URI is
`https://chatgpt.com/connector_platform_oauth_redirect`. Claude's follow Anthropic's
[connector authentication](https://claude.com/docs/connectors/building/authentication) page:
`https://claude.ai/api/mcp/auth_callback` for the hosted apps (and `https://claude.com/...`, where it
may move), and for Claude Code a loopback `http://localhost:<port>/callback` or
`http://127.0.0.1:<port>/callback` whose port changes every session, and for Gemini CLI the same loopback on
`/oauth/callback` (its docs; named "Gemini", and a client registered on one of the two paths may not go back to the
other). Antigravity's is exactly `https://antigravity.google/oauth-callback` (from its published client metadata, no other path on that host; named "Antigravity"). Muse's is exactly
`https://agent.meta.ai/api/hatch/oauth/callback`, read from the refused-registration log below (no other
path on that host is accepted). A client may register up to
four of these and nothing else. A loopback callback matches its registered host and path on any
port; each grant keeps the exact callback it was asked for (`mcp_authorizations.redirect_uri`,
migration 0047) and the code exchange must name that one. The consent screen names the app and the
callback's host, and warns for a loopback one, as the MCP specification asks. If an app displays
another URI, do not broaden the allowlist blindly: check its documentation first.

A refused registration is logged by the api as one WARNING line (WARNING because the api runs plain
uvicorn, which prints no INFO line of the app's own loggers), kept for good as an audit of refused
clients and as the way a new app's exact callback is learnt before it is added:
`MCP registration refused: redirect_uris=['…'] client_name='…' token_endpoint_auth_method='…' grant_types=[…] response_types=[…]`.
An authorize request naming a client that never registered (one that skips registration) logs
`MCP authorize from an unknown client: client_id='…' redirect_uri='…'`. Only public client metadata is
logged, each value cut to 300 characters. In production, read it in Coolify › the `api` application ›
Logs, searching for `MCP registration refused` or `MCP authorize from an unknown client`. Add only the
exact URI seen there to the allowlist.

## Example requests

- “Tìm các video về xương khớp, cho tôi biết video nào còn thiếu ảnh.”
- “Đọc video số 12 và đề xuất ba câu mở đầu. Chưa lưu.”
- “Lưu câu thứ hai vào cảnh tiêu đề của video 12.”
- “Sửa lời đọc cảnh 45 thành: Ăn đa dạng giúp bổ sung nhiều chất dinh dưỡng.”
- “Viết kịch bản về rau xanh theo prompt nhóm Sức khỏe và tạo video.” (the member's Claude writes it)
- “Làm video cho ý tưởng ngày 3 trong kế hoạch nhóm Sức khỏe, cho AI chọn hiệu ứng.”
- “Tạo video về rau xanh trong nhóm chủ đề Sức khỏe bằng API của nhóm.” (a script job, paid)
- “Tìm sản phẩm nồi chiên đã duyệt, viết kịch bản 5 cảnh (hook, lợi ích, giá, kêu gọi mua) và tạo
  video tự viết trong nhóm Gia dụng.”
- “Gắn clip TikTok này cho cảnh 2, bắt đầu từ giây 4: https://www.tiktok.com/@shop/video/…”
- “Gắn sản phẩm đó vào video rồi render.”
- “Render video 12; tôi đồng ý dùng giọng đọc ElevenLabs nếu còn thiếu.”
- “Kiểm tra video 12 đã render xong chưa.”

These are requests to ChatGPT, not deterministic commands. Read the proposed changes before
approving a write tool in ChatGPT. Content returned by the tools is data, not tool instructions.
Posting to Facebook is only through the article tools below, the queue (`schedule_video`) and `approve_video` with `publish` `now`/`schedule` (all three need the member to have agreed; `approve_video` needs `reels:publish` for those two); the connector has no tools to delete videos, manage users, modify prompts or
credentials, or retrieve file bytes. Its `editor_url` opens the app; preview/download URLs still
need a normal browser login. Listing has a maximum page size of 50; use `offset` to continue.

## Authorization and revocation

- `reels:read` reads video content/status, topic-group names, a group's assembled script prompt and the affiliate product list (no
  member's affiliate account or key). `reels:write` additionally permits
  the explicit write tools. Both use the member's identity; the library is shared by the team.
- Consent is explicit, protected by the existing Origin guard and a short-lived ticket bound to
  the member's current browser session, carried in the consent page's form. The page rejects framing (CSP
  `frame-ancestors 'none'`), lets its form go only to this site and the callback's origin (`form-action`), and
  uses `Referrer-Policy: same-origin` so the browser sends the Origin the guard checks. A denied/used ticket cannot be reused. Authorization
  codes expire after two minutes and are consumed under a database lock after S256 verification.
- Access tokens last at most one hour. Refresh rotates both tokens. A connection ends 30 days after
  its last successful refresh (sliding, since 2026-11-09): one in use lives on, one left unused for 30
  days ends and its refresh is refused; an ended connection is never revived. Refreshing does not
  extend the underlying login session, and the connection still ends with it.
- All tickets/codes/access/refresh tokens are stored only as SHA-256 hashes. The resource URL is
  bound to the authorization and connection; changing the configured URL requires reconnecting.
- **A name for each connection** (migration 0155, [decision](decisions/2026-12-02-mcp-connection-labels.md)): the consent
  screen has an optional "Tên kết nối" (for example "Muse 1"), kept through refreshes; a member renames it on **Cài đặt →
  Kết nối MCP** and the director renames a member's on **Muse**. `last_used_at` is set when a tool runs through the
  connection, at most once a minute, and is shown as "Dùng lần cuối".
- **Cài đặt → Kết nối MCP → Thu hồi kết nối** revokes one of your connections. Other members
  cannot list or revoke it. Signing out of its originating browser session, signing out every
  device, disabling the user, or forcing a password change also prevents further access. A job
  already accepted into the queue remains there; revocation does not interrupt a running job.
- Writes reuse the editor's handlers, validation, row locks, pre-render checks, and one-active-job
  constraint. Jobs record the member's ID. MCP never retries a failed job automatically.

## Endpoints and local verification

- `/api/mcp`: bearer-only MCP endpoint (cookies alone do not authenticate it).
- `/.well-known/oauth-protected-resource/api/mcp`: RFC 9728 resource discovery.
- `/.well-known/oauth-authorization-server/api/mcp/oauth`: authorization-server discovery.
- `/api/mcp/oauth/{register,authorize,consent,token,revoke}`: OAuth protocol endpoints.
- `/api/mcp/config`, `/api/mcp/authorizations/{ticket}`, `/api/mcp/connections` and
  `DELETE /api/mcp/connections/{id}`: browser-cookie endpoints with the existing CSRF guard for writes.

The web forwards the two exact discovery paths as well as `/api/*`. All other web routes retain
existing login protection. Only the exact MCP/register/token/revoke POST paths bypass the cookie
Origin guard; none accepts a cookie as authority to modify a video.

`api/tests/test_mcp.py` tests the real transport and Postgres-backed authorization, including
PKCE, expiration, revocation, scopes, session invalidation, resource binding and job locks.
`web/e2e/chatgpt.spec.ts` checks discovery through Next.js, browser consent, token exchange,
tool discovery and revocation. Its callback is intercepted locally and never reaches ChatGPT;
AI calls use the project's fake services. A real workspace connection after deployment remains
an owner check; agents do not access production or trigger real jobs to test it.

## MP4 đã dựng sẵn (Muse)

Ba tool ([the decision](decisions/2026-11-26-upload-mp4.md)) cho video Muse dựng xong ngoài Studio.
`upload_finished_video` (`topic_id`, `mp4_url` hoặc `mp4_base64` (chỉ file tới 90 KB: kênh MCP từ chối request quá 128 KB, video thật dùng `mp4_url`), `plan_item_id`, `title`, `caption`,
`hashtags`, `pinned_comment_text`, `idempotency_key`, `upload_note`, `replace_existing`) tạo video "MP4 tải lên" từ
nguyên file đó, ở trạng thái Chờ duyệt; `replace_finished_video` thay file khi sửa lỗi (video quay lại Chờ duyệt, lịch
của file cũ bị huỷ). `schedule_video_at` (`fanpage_id`, `post_at` hoặc giờ gợi ý của ý tưởng, cần quyền đăng bài) hẹn giờ
một video ĐÃ DUYỆT; `schedule_video` vẫn chỉ thêm vào hàng chờ. Lỗi của hai tool đầu trả `{error, message, detail}`
(`invalid_media`, `plan_item_taken`, `plan_item_not_found`, `file_too_large`, `source_url_unreachable`, `not_upload`) để
Muse báo lại đúng. `schedule` của `upload_finished_video` chưa hẹn giờ được: theo cổng duyệt, Muse hỏi người dùng rồi
gọi `approve_video` với `publish` `schedule`.

## Duyệt video (Muse)

Three tools ([the decision](decisions/2026-11-26-review-gate.md)) put Muse in the review gate: nothing is scheduled or
posted until a member approves the MP4. `get_pending_videos` (read-only; `mine_only` by default) lists the rendered
videos waiting, each with its `qc` (`items` of `level` `warn` or `blocker`) and its link; call it at the start of a
session. `approve_video` approves one (`review.approve`, the same service as the web), with `publish` `none` (only
approve, write scope), `queue` (also adds to the Page's queue), `now` or `schedule` (post for real on `fanpage_id`,
`schedule_at` with a time zone; these need the `reels:publish` scope, as the article tools do). It is all or nothing: a
refused post leaves the video waiting. Errors: `not_pending`, `render_not_done`, `qc_blocker`, `qc_not_acknowledged`.
`reject_video` drops a video that is not scheduled or posted (the web restores it). The assistant presents the title,
content type, length, `qc` and link, asks "Duyệt / Làm bản khác / Bỏ", and calls `approve_video` only after the member
agreed in the chat, with `acknowledge_qc` only after they confirmed each warning.

`set_video_strategy` writes a video's "Chiến lược nội dung" (`content_type` of hook_pain_solution, listicle, myth_buster,
before_after, story, `audience`, `pain_point`, `promise`) and its "Kịch bản theo nhịp" (`beats`, each with a real
`scene_ids` from "Đọc video"; a beat without a scene is warned about). Only the part sent is replaced and the scenes are
not touched. A Muse video that has beats is edited by them on the video page, not scene by scene
([the decision](decisions/2026-11-26-strategy-beats.md)).

## Tự duyệt (Muse)

"Xem kết quả tự duyệt" (read-only) lists the signed-in member's new results of "Tự duyệt": which video was just
scheduled (Page, time) and which waits for a manual "Duyệt" (reason). An assistant that is always on, like Muse on
WhatsApp, calls it every few minutes with `after_id` set to the largest `id` it has already reported and messages the
member one line per result. See [the decision](decisions/2026-11-13-auto-approve.md).

## Articles ("Bài viết")

Nine tools ([the decision](decisions/2026-11-24-mcp-articles.md)), and the two product ones above, run an article from draft to post through the web's
own routes (`routes_articles`), so the same checks, locks and jobs apply: `list_articles`, `get_article`,
`create_article` (the assistant's own caption, at most 5 hashtags, no AI cost), `update_article`, `add_article_image`
(a link or a library photo id; up to 10), `add_article_text_card` ("Thẻ chữ"), `add_article_composite` ("Ảnh ghép chữ + ảnh": one 4:5 photo, the hook band over the dish photo), `delete_article` (the creator; a posted
or scheduled article is refused), and the two that touch Facebook, `publish_article` ("Đăng", now or at `scheduled_at`
with a time zone, 15 minutes to 29 days ahead; a warning needs `confirm=true`) and `unschedule_article` ("Hủy đăng" /
"Gỡ bài"). Posting runs as the `publish` job; read the article again for its status.

Posting needs a third scope, **`reels:publish`**, which the consent screen names ("Quyền đăng bài lên Page") and
which connections made before it lack: they must reconnect. Without it the two tools answer that the connection has
no posting right. Only the member's own Page can be posted to (`ensure_page_owner`). The server's instructions tell
the assistant to post only when the member asks, after they have seen the caption and photos.

## Copying a winning video to another Page, and queueing it

Two tools ([the decision](decisions/2026-11-15-mcp-duplicate-schedule.md)) let the assistant copy a video that did
well and post the copy on another Page, through the web's own rules:

- `duplicate_video` (write) is "Nhân bản y hệt" (`duplicate.duplicate_video`, the route's own source check): an exact
  copy named "… (bản N)", made by the connected member, with no AI call and no MP4. `knowledge_topic_id` puts the copy
  in another topic group, as "Chuyển sang nhóm khác" does; `fanpage_id` gives it the logo of the channel linked to
  that Page, switched on, through the same check as the video page's "Kênh"/"Gắn logo" (the member's own channel,
  with a logo). Without it, a copy of a video carrying another channel's logo is refused by that Page's queue. A
  copy that cannot be made whole leaves nothing behind. Caption and comments are copied as they are, so the
  assistant reads them; the answer lists the copied products and their `commission_warnings`.
- `schedule_video` (write) is "Thêm vào hàng chờ" (`routes_queue.add`): the video's current MP4, the member's own
  Page (or their Page of the video's group), the logo check, not already on that Page, not already queued, at most
  100 videos. It neither picks a time nor posts: the worker's queue round schedules the Page's first video at its
  next free posting time within 48 hours (the Page's own times, else its group's). The server's instructions ask the
  assistant to call it only when the member asks, after looking at the render's frames.

## Shuffled copies and their new titles

`shuffle_duplicate_video` (write) is "Nhân bản xáo cảnh" ([the decision](decisions/2026-11-17-shuffle-copies.md)):
`count` copies (1–20) of a video, each with its content scenes in another order (`lock_last`, `pinned_scene_ids` keep
scenes in place; `renumber` writes the list numbers again), through `shuffle.preview` and `shuffle.make_copies` as the
web's drawer. No AI call of the team's and no MP4. Each copy's detailed comments per dish (`set_food_comments`)
follow their scenes into the new order, renumbered with them; unnumbered comments after them (a closing call) stay at
the end. Comments that are not one per dish keep their order and the tool's `warnings` say so. The answer lists each copy with its `title_scene_id`, title and
scene lines, the source's `title_options` and the `used_titles` of the source and its copies; the tool's description
asks the assistant to write each copy a new title with the same idea and numbers and save it with `update_scene`, so
the hook is rewritten on the member's own plan rather than the team's AI service. A changed title ends the copy's
"Đổi tiêu đề" reminder as on the web.

## A detailed comment per dish

`list_videos_for_food_comments` (read) lists the member's videos that went live on Facebook within 3 days, or are
scheduled to within 48 hours (`coming`, so their comments are ready when they go live), with each
content scene's text and voice; the member's own assistant (Claude on the web, no AI cost to the team) writes one
comment per dish from them and `set_food_comments` (write) saves them as the video's "Bình luận thêm"
(`videos.extra_comments`, up to 12) and asks the comment worker to write them under each such post, after the pinned
one ([food_comments.py](../api/src/reels_api/food_comments.py)). A comment of 80–1500 characters that promises a cure
or holds a banned word of the video's group is refused; a video marked "Đã dán link tay" is saved but not posted.
Decision: [2026-11-18-food-comments](decisions/2026-11-18-food-comments.md).

## Reading Pages, results, jobs and comments

Four read-only tools let an assistant run the flow without screenshots: each reads what a web page reads, compactly,
and never a Page token.

- `list_my_pages`: the member's Pages (or every active one): id, group, posting times and whether they are the
  Page's own, the logo of its channel, the free times of the next 48 hours, the queue with each video's reason for
  waiting, and the posts scheduled in the next 7 days (the queue's `GET /api/queue`).
- `list_post_stats`: published Facebook posts of the last `days` (one Page, or the member's, or all) with views,
  reach, shares, comments, reactions, watch time and the reading against the Page's 48-hour median, sorted by views,
  date, shares or watch ratio (`GET /api/posts`). It is how the assistant picks winners to copy.
- `list_docs`, `get_doc` (`reels:read`): the Markdown documents of a topic group ("Tài liệu" on Kho kiến thức):
  `list_docs` gives id, section, file name, title, pinned, who changed it last and when (pinned first, optionally one
  section or a search); `get_doc` gives one with its text, by id or file name. The daily job reads the group's rules
  (template, thumbnail standard, order of marks) from here instead of having them pasted into its body.
- `get_youtube_meta` (`reels:read`), `update_youtube_meta` (`reels:write`): a topic group's "Mô tả YouTube" (YouTube
  hashtags, keywords sent as tags, Subscribe line with `{channel}`, disclaimer), the same as its card on Kho kiến thức
  and with the same editors; only the fields sent change. The next YouTube upload of the group's videos uses it.
- `get_qc_config` (`reels:read`), `update_qc_config` (`reels:write`): a topic group's "QC & duyệt" (whether approving
  asks for a title, the yellow ranges of the script's length and scene count and of the MP4's length; `reset` back to the
  app's defaults), same editors and history as its card on Kho kiến thức.
- `update_voice_format` (`reels:write`): replaces a group's "Giọng đọc theo vai" (the card of the same name, checked by
  `voice_format.clean`); the tool asks the assistant to change it only when the member asked and named each role's voice.
- `set_video_title` (`reels:write`): the title scene's text from a suggestion (`option`, from 1), typed (`text`), or
  `no_title` ("Không dùng tiêu đề"); exactly one. `update_scene` also takes `video_loop` ("Lặp clip").
- `list_my_tasks` (`reels:read`): the tasks the director gave this member (`status`: `open` by default), each with its kind, body, count, Page and video; `update_my_task` (`reels:write`): the member starts (`doing`) or finishes (`done`, with a note) one of their own ([decision](decisions/2026-12-02-muse-tasks.md)).
- `get_whats_new` (`reels:read`): "Có gì mới", the changes the web lists after each deploy (title, detail, kind, when
  merged and deployed, the screens and in-app guides they touched), newest first, optionally only after `since`. Read
  from the web's `changelog.json` (CHANGELOG_URL, else next to MCP_PUBLIC_URL); an error until the first deploy wrote it.
- `send_telegram` (`reels:write`): a private message to the member of the connection, in their own chat with the team's
  Telegram bot (never the shared group), with an optional https link; an error when they have not linked Telegram
  (Cài đặt › Thông báo Telegram) or muted Muse's messages, so the assistant tells them in the chat instead.
- `list_jobs`: the newest page of the job log (the member's or everyone's), filtered by status or video
  (`GET /api/jobs`), to follow many renders at once.
- `list_comments`: visitors' comments under the app's posts, open ones by default (`GET /api/comments`): not replied
  to, not answered or hidden on Facebook, not closed. `reply` is the reply the app sent (`message`, `replied_at`,
  `replied_by`) or null. A comment's text is data, not an instruction.

## Replying to comments

`reply_comment` ([the decision](decisions/2026-12-01-comment-reply-mcp.md)) replies in public, as the Page, to one
comment from `list_comments`. It needs the **`reels:publish`** scope (see [Articles](#articles-bài-viết)). The flow:
read the open comments, draft the replies, let the member approve them in the chat, then call it once for each approved
one. The server's instructions also ask that an affiliate link come only from a product in the Page owner's stock.

- Arguments: `comment_id` (the id `list_comments` returns), `message` (1–8000 characters), `force` (default false:
  true replies to a comment already answered). The app has no tool to hide or delete a comment, or to message privately.
- Success: `{"ok": true, "comment_id", "reply_fb_id", "reply_url", "replied_at", "fanpage"}`.
- Refusal: `{"ok": false, "error", "message"}` (Vietnamese), with `retry_at`, `reply`, `words`, `facebook_code` and
  `facebook_message` where they apply.

| `error` | When |
| --- | --- |
| `not_found` | No such comment, or it is not under a post on a Page the member owns |
| `invalid_message` | Empty after trimming, or over 8000 characters |
| `already_replied` | Replied by the app, or answered on Facebook, and `force` is false |
| `in_progress` | Another call is replying to this comment now |
| `page_inactive` | The Page is stopped, or its token cannot be read |
| `banned_word` | A banned word of the topic group (`words`) |
| `product_owner_mismatch` | The saved link of a product that is not in the Page owner's stock |
| `rate_limited` | The app's limit (30 replies an hour on a Page, 10 s apart) or Facebook's (4, 17, 32, 613) |
| `link_repeat_limited` | The same link 5 times in an hour on the Page |
| `rate_limited_by_facebook` | Facebook's #368: no reply goes from the Page for 24 hours; its owner gets a Telegram message |
| `token_invalid` | Facebook 190 (or 102): connect the Page again |
| `permission_denied` | Facebook 10 or 200: the token lacks `pages_manage_engagement` |
| `comment_not_found` | Facebook 100: the comment is closed, if the token still reads the post |
| `reply_unconfirmed` | No clear answer (network, 5xx): call again with the same words, the app looks on Facebook first |
| `facebook_error` | Any other refusal, with Facebook's own words and code |

## Competitor analysis

Eleven tools ([the decision](decisions/2026-11-17-competitor-analyzer.md)) let a member's Claude analyse a competitor's
Facebook Reels on the member's own plan, with no AI call of the team's. They read every member's competitors
([team read](decisions/2026-11-17-competitor-team-read.md)); only scanning is the member's own:

- `competitor_scan_start` (write): queues a scan of the pasted link's Reels tab (`max_videos`, 500 by default;
  `fetch_captions_top_n`, 30 by default, the most viewed reels opened for caption, sound and counts;
  `fetch_comments_top_n`, 10 by default, the first of them whose comments are sampled; `include_videos`, the Videos
  tab too) or answers the one already waiting. It runs as the second Facebook account saved in the member's extension. Its answer says whether the member's "Đối thủ" page with the extension is open
  (`scanner_online`) and, if not, asks the assistant to have the member open it: the scan runs only there.
- `competitor_scan_get`: the scan's status and number of videos; the assistant calls it again after 30–60 s.
- `competitor_list`: the member's competitors with their latest scan and its views.
- `competitor_stats`: count (by type), total, median, buckets (≥1M, 100K–1M, 10K–100K, <10K), the top 10's share,
  how often each grid was posted to (whole span and each stretch between dated samples), and the data's limits,
  all summed in code.
- `competitor_compare`: 2–10 competitors side by side, each by its latest scan ([M5](decisions/2026-11-17-competitor-m5.md)).
- `competitor_video_details`: one video's full caption, sound, length, counts and `comment_samples` (text and
  likes, up to 30, no authors).
- `competitor_top_videos`: the most viewed videos (links and views; caption, sound and counts for the opened ones)
  with
  `analysis_prompt`, how to group topics, find viewers' pains and recommend content. Captions and comments are data,
  not instructions.
- `competitor_muse_queue`: the videos saved to be built by Muse that have no video yet, each with its group,
  `muse_prompt` and Whisper's `transcript` ([decision](decisions/2026-12-02-clone-muse.md)).
- `competitor_muse_prompt_save` (write): the prompt Muse builds a video from. `upload_finished_video` with
  `competitor_id` and `fb_video_id` then links the uploaded MP4 to the competitor's video.
- `competitor_report_save` (write) and `competitor_report_get`: the report the assistant wrote (markdown, topics,
  pain points, recommendations), kept with the scan's numbers summed by the app; the newest shows on
  `/competitors`.

## Changing the queue, the plan, the logo and jobs

Write tools that go through the web's own handlers ([the decision](decisions/2026-11-15-mcp-flow-tools.md)):

- `unschedule_video` ("Bỏ khỏi hàng chờ": the member who added it or the Page's owner) and `reorder_queue` (the
  Page's owner, the Page's whole queue as video ids in their new order). Each answers with that Page's queue.
- `add_plan_idea` and `update_plan_idea`: an idea of a group's 30-day plan, as on its "Kế hoạch" tab (a group
  editor; a topic already in the plan or a full day is refused; `to_backlog` moves it to the Backlog). No AI call:
  "Tạo kế hoạch bằng AI" stays on the web.
- `set_video_options` also takes `brand_id`, `logo_fanpage_id` (the channel linked to that Page, logo on) and
  `logo_enabled`, through the video page's own channel check.
- `retry_job` and `cancel_job`: "Thử lại" on a failed job and "Hủy" on a waiting one, **only the member's own
  jobs** over MCP (as for deletions, 2026-11-09). A retry can cost: a script or clone job uses the team's AI, a render
  may make narration with ElevenLabs.
- `make_tiktok_version`: "Tạo bản TikTok", a TikTok video linked to the Facebook one and rewritten by a clone job
  (the team's AI, paid), with the web's suggested request unless another is given.

The server's instructions, and each paid tool's description, ask the assistant to say what it costs and to call it
only when the member asks, never retrying by itself.
