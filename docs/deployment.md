# Deployment & Operations

## Current State

Development runs locally (below). Production runs at reels.quangdang.xyz; its one-time setup is in
the README ("Triển khai (CI/CD)").

**Development host:** a Windows 10 Pro machine (Intel i7-8700). The render core runs natively,
without Docker: Python 3.12 and FFmpeg are installed with winget (`Python.Python.3.12`,
`Gyan.FFmpeg`), and the package is installed into `worker/.venv`. If `python` opens the Microsoft
Store, disable the alias under "App execution aliases" or call the installed interpreter
directly.

Postgres runs in Docker (Docker Desktop with WSL2) via `docker compose up -d postgres`; `api`, the
worker, and `web` run natively in development, and the api venv also installs `../worker`. On the
first start of an empty volume,
`docker/postgres-init/` creates `reels_test` (pytest) and `reels_e2e` (Playwright) next to the dev
database. Use `127.0.0.1` rather than `localhost` in local URLs: on this host `localhost` tries IPv6
first and adds a 5-second delay. The setup commands are in the README.

**macOS/Linux:** `scripts/dev.sh` does the whole local start in one terminal (needs uv, Docker, Node
and FFmpeg): Postgres, `.env` from `.env.example` if missing, `api/.venv` rebuilt with uv on the
Python in `.python-version` whenever it is missing, on another Python, built for another folder or
behind a `pyproject.toml`, `alembic upgrade head`, `npm install` when the lock file changed, then api
(auto-reload), worker and web with labelled output. Ctrl+C, or any one of them stopping, stops all
three. The compose project is named `reels-studio`, so moving the repo keeps the same database.

**Render budget:** rendering must take no longer than 2× the video length on this host.

## Production

| Part | Where | How it is built |
|---|---|---|
| `api` | Coolify application, Dockerfile build pack, base directory `/`, Dockerfile `/api/Dockerfile` | Coolify builds [api/Dockerfile](../api/Dockerfile) from git; it installs FFmpeg to check scene clips |
| worker | Coolify application, base directory `/`, Dockerfile `/api/Dockerfile.worker`; no domain | Coolify builds [api/Dockerfile.worker](../api/Dockerfile.worker) (the api image plus FFmpeg, and Node 22 with the pinned HyperFrames CLI, GSAP and its headless Chrome for "Cảnh động"; the build renders a short test scene. It also installs `onnxruntime` and downloads the LaMa model (about 200 MB) and PP-OCRv4's text detector (about 5 MB) of "Sửa ảnh", each at a pinned revision and SHA-256 checked, then erases a test box and finds test words with them) |
| storage | Host folder `/data/reels-storage`, owned by uid 10001, mounted at `/data/storage` in both the api and the worker | Created once by hand on the server |
| `postgres` | Coolify standalone PostgreSQL 17, database `reels`, not public | Not redeployed by CI; Coolify Scheduled Backups |
| `web` | Cloudflare Workers, worker `reels-studio-web` ([web/wrangler.jsonc](../web/wrangler.jsonc)) | `@opennextjs/cloudflare` in GitHub Actions |

- **Images build from the repo root** ([.dockerignore](../.dockerignore)), because both
  install `worker/` (`reels_render`) next to `api/`. Both run as uid 10001.

- **Automatic footage** uses the worker's existing Node 22 and `yt-dlp[default]` (including its bundled YouTube
  JS solver), installed from `api/pyproject.toml`. It does not fetch solver code at runtime. Local workers need
  Node 22 on PATH as well as FFmpeg. Enable the shared switch on Cài đặt › AI và nguồn tư liệu once after deployment; the active
  LLM must accept images. Public YouTube downloads may still be blocked, in which case video stock/photo fallback
  runs automatically. No new environment variables are required.

- **Why Workers, not Pages:** the web app needs a server runtime for `proxy.ts` and the `/api/*`
  rewrite. Cloudflare runs full Next.js through OpenNext on Workers; the old Pages adapter is
  deprecated. Next.js 16's `proxy.ts` is Node middleware, which OpenNext Cloudflare supports only
  as experimental: the build prints a warning. Keep `proxy.ts` to a cookie check.
- **One origin is kept:** the worker forwards `/api/*` to `API_URL` (the Coolify api domain),
  baked in at build time. The browser only talks to the web domain, so the session cookie stays
  first-party. The api's own domain is public too; the `Origin` check still guards it.
- **Static assets:** the worker does not run in front of them, so `next.config.ts` headers do not
  apply; [web/public/_headers](../web/public/_headers) makes `/_next/static/*` immutable for a year
  (Cloudflare's default is `max-age=0, must-revalidate`, one revalidation per file per page load).
- **Delivery:** [.github/workflows/ci-cd.yml](../.github/workflows/ci-cd.yml). Every PR
  runs api pytest with FFmpeg on four machines at once, each taking every 4th test (`PYTEST_SHARD`,
  see `api/tests/conftest.py`; a skipped test fails the job), both Docker
  image builds and the render parity test inside the worker image, worker pytest with FFmpeg, web
  typecheck + lint + Cloudflare build, and E2E (with a real worker and fake Claude/Pixabay) on eight
  machines at once, each taking every 8th test of `playwright test --list`. A draft PR runs only the
  quick jobs (api, worker, web); E2E and the image job run once it is ready for review, and the quick
  jobs run again then only if they did not pass on that commit. When they are skipped, the
  `api-passed` job reports `api (1)`…`api (4)` as passed, since `main`'s ruleset requires those
  exact names and a skipped matrix job reports only `api`. A PR that changes only `docs/` or
  `.md` files runs no CI. A push to `main` runs every job, unless its files are exactly the merged
  PR's last commit and every check passed there (the `passed` job; `main` requires PRs to be up to
  date before merging, so this holds for a merge, squash or rebase). Then, with every check passed,
  it deploys in order, each waiting for Coolify to report `finished`: the api (it runs the
  migrations), then the worker, then `npm run deploy` in `web/` (after writing `public/changelog.json` for "Có gì
  mới" from the merged PRs, [web/scripts/changelog.ts](../web/scripts/changelog.ts); no secret needed), then tells the team's Telegram
  group what the deploy brought ([web/scripts/telegram-changelog.ts](../web/scripts/telegram-changelog.ts); only with the repo secrets
  `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`, and the optional variable `WEB_URL` for the link). Coolify auto-deploy must stay off,
  or a push deploys before the tests pass.
- **CI broken by GitHub:** during a GitHub Actions incident a run can end as failure without creating
  some of its jobs, and the required checks it never created stay "Waiting for status".
  [.github/workflows/ci-rerun.yml](../.github/workflows/ci-rerun.yml) runs every 20 minutes and reruns,
  once, the newest CI/CD run of `main` or an open PR that failed with no job failing (script:
  [.github/scripts/rerun-stalled-ci.sh](../.github/scripts/rerun-stalled-ci.sh), `DRY_RUN=1` to try it
  locally). A run with a failing test is never rerun; one already rerun is rerun by hand ("Re-run all
  jobs", not "Re-run failed jobs").
- **Database URL:** the api's `DATABASE_URL` is the Postgres internal URL Coolify shows
  (`postgres://…`); `config.database_url()` rewrites a driverless `postgres://`/`postgresql://`
  scheme to `postgresql+psycopg://`.
- **Migrations** run in the api container on every start (`alembic upgrade head`), before uvicorn.
  Keep revision ids unique and the history in one line (`api/tests/test_migrations.py` checks both).
  The Page's TikTok account is migration 0081, after 0080's extra comments; the 0080 id in the
  original TikTok decision was corrected before merge. After bringing in `main`, check that a new
  migration still follows its latest revision without changing migrations already on `main`.
  Write migrations so the previous api and worker versions keep working until the whole deploy
  finishes. A new job kind is only understood once the new worker is up: one queued in between
  fails and needs "Thử lại".
- **GitHub environment `production`:** secrets `COOLIFY_WEBHOOK` (api), `COOLIFY_WORKER_WEBHOOK`,
  `COOLIFY_TOKEN`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`; variable `API_URL`.
- **PRs with auto-merge on stay up to date:** `main` requires a PR to be up to date before it merges,
  so after each push to `main`
  [.github/workflows/pr-auto-update.yml](../.github/workflows/pr-auto-update.yml) updates every open
  PR that has auto-merge on and is behind (script:
  [.github/scripts/update-auto-merge-prs.sh](../.github/scripts/update-auto-merge-prs.sh), `DRY_RUN=1`
  to try it locally); its CI runs again and auto-merge merges it once every check passes. A PR without
  auto-merge, or one that conflicts with `main`, is left to its author. It needs the repository secret
  `AUTO_UPDATE_TOKEN`: a fine-grained token of a person with write access, for this repository only,
  with Contents and Pull requests read and write (a commit made with the workflow's own `GITHUB_TOKEN`
  starts no CI). Without it the workflow only warns. When the token expires, its owner makes a new one.
- **Rollback:** api or worker — redeploy an earlier deployment in Coolify; web — `npx wrangler
  rollback` in `web/` or the Workers dashboard. A rollback does not revert migrations.
- **Checked by hand after infrastructure changes** (only real infrastructure shows them): MP4
  seeking through Cloudflare (Range requests), a photo uploaded through the api appearing in a
  worker render (shared storage), and render time on the VPS.

## Environment Variables

**See:** [.env.example](../.env.example); keep this table in sync with it. The api, the
worker, and the render core read `.env` at the repo root; a real environment variable wins, even
when set to an empty string. Containers use real environment variables only.

| Variable | Purpose |
|---|---|
| `ANTHROPIC_API_KEY` | worker and api: Claude API, used when no Claude key is saved on Cài đặt › AI và nguồn tư liệu (keys for other LLM providers are entered only there) |
| `CLAUDE_MODEL` | worker and api: Claude's model when none is set on Cài đặt › AI và nguồn tư liệu; the default is `claude-sonnet-5-5` |
| `PIXABAY_API_KEY` | api: the scene picker's default stock source (and the render core CLI); a key pasted on Cài đặt › AI và nguồn tư liệu wins over it |
| `PEXELS_API_KEY` | optional, api: a second picker source (locale vi-VN); without it (or a key pasted on Cài đặt › AI và nguồn tư liệu) the picker hides Pexels. Openverse needs no key |
| `UNSPLASH_ACCESS_KEY` | optional, api: Unsplash's Access Key (free "demo" plan, 50 searches an hour for the team); a key pasted on Cài đặt › AI và nguồn tư liệu wins. Without either, the picker shows Unsplash greyed out ("chưa cấu hình key") and searching it says so. Wikimedia Commons needs no key |
| `WIKIMEDIA_API_URL`, `UNSPLASH_API_URL` | tests and E2E only: point the two sources at `api/scripts/fake_services.py`; unset in production |
| `OPENVERSE_CLIENT_ID`, `OPENVERSE_CLIENT_SECRET` | optional, api: a registered Openverse application for its higher rate limits; without them Openverse is called anonymously, and a failed token exchange falls back to anonymous |
| `MEDIA_CLEANUP_ENABLED`, `MEDIA_CLEANUP_DAYS` | worker, optional: `true` turns on the nightly cleanup of posted videos' media files after `MEDIA_CLEANUP_DAYS` (30 by default, at least 7); off when empty ([decision](decisions/2026-11-27-media-cleanup.md)) |
| `STORAGE_DIR` | api and worker: the shared files folder; `/data/storage` in production, `data/storage` at the repo root when empty |
| `DATABASE_URL` | api and worker: dev database; in production the Coolify Postgres internal URL |
| `TEST_DATABASE_URL` | api: pytest database `reels_test` |
| `REVIEW_GATE` | api, optional: `on` makes a rendered video wait for a member's approval before it can be scheduled or posted ([decision](decisions/2026-11-26-review-gate.md)); empty or anything else keeps the gate off ([decision](decisions/2026-11-27-review-gate-off.md)) |
| `ALLOWED_ORIGINS` | api and worker: comma-separated origins allowed to change data; the default is `http://localhost:3000`; in production the web domain. The worker builds the links in Telegram messages from it, so without it they point at localhost |
| `INSTAGRAM_VIDEO_BASE_URL` | api, optional: public https address Instagram fetches a Reel's MP4 from (`video_url`); empty uses the first https origin of `ALLOWED_ORIGINS` (the web domain). With neither, the MP4 is sent by resumable upload |
| `MCP_PUBLIC_URL` | api, optional: public web URL ending in `/api/mcp`; enables private ChatGPT and Claude MCP/OAuth. Empty disables it. HTTPS required except localhost; the origin must be in `ALLOWED_ORIGINS`. See [chatgpt.md](chatgpt.md) |
| `TELEGRAM_BOT_TOKEN` | api + worker, optional: the team's Telegram bot (the same token as the repo secret of "Có gì mới"), for private messages to each member ([Telegram](#telegram)). Empty turns them off |
| `TELEGRAM_CHAT_ID` | api + worker, optional: the team's shared group (the same id as the repo secret), for the bot's daily summary at 21:00 Vietnam time. Empty: no summary |
| `COMMENT_REPLIES_PER_HOUR`, `COMMENT_REPLY_GAP_SECONDS`, `COMMENT_REPLY_LINK_REPEATS` | api, optional: the limits of replies to visitors' comments on one Page (MCP `reply_comment`): replies an hour (30), seconds between two (10) and replies an hour with the same link (5). Facebook publishes no figure ([decision](decisions/2026-12-01-comment-reply-mcp.md)) |
| `TELEGRAM_API_URL` | api + worker, tests only: the Bot API's address; tests point it at the fake services |
| `CHANGELOG_URL` | api, optional: where the MCP tool `get_whats_new` reads the web's `changelog.json`; empty: the origin of `MCP_PUBLIC_URL` + `/changelog.json`. Tests point it at the fake services |
| `REELS_SERVER`, `REELS_NODE_TOKEN` | render machine only (`python -m reels_api node` on a member's computer), never the api or the worker: the web address and the machine's token from Cài đặt › Máy render. `api/scripts/render-node.ps1` sets both for its run. See [Render machine](#render-machine) |
| `COOKIE_SECURE` | api: `true` adds the Secure flag to the session cookie; set on the Coolify application, empty on localhost |
| `ELEVENLABS_API_KEY` | api + worker: scene narration and the voice list; a key pasted on Cài đặt › AI và nguồn tư liệu wins over it; with neither, a render with voice text fails with a clear reason |
| `VIENEU_API_KEY` | api + worker, optional: VieNeu's Vietnamese narration voices (`vn_sk_…`, from VieNeu's Nhà phát triển page); a key pasted on Cài đặt › AI và nguồn tư liệu wins over it. With a key, VieNeu's voices join the voice picker beside ElevenLabs'; a video whose voice is a VieNeu one (`vieneu:<name>`) is read by VieNeu |
| `GOOGLE_TTS_API_KEY` | api + worker, optional: Google Cloud Text-to-Speech's Vietnamese voices (an API key from Google Cloud Console, `AIza…`; the project needs billing and the Cloud Text-to-Speech API turned on, and the key is best restricted to that API); a key pasted on Cài đặt › AI và nguồn tư liệu wins over it. With a key, Google's `vi-VN` voices join the voice picker; a video whose voice is a Google one (`google:<voice name>`) is read by Google |
| `IMAGE_GEN_API_KEY` | worker: AI photos for scenes that have none (Gemini via Google AI Studio); a key pasted on Cài đặt › AI và nguồn tư liệu wins over it; with neither, an image job fails with a clear reason |
| `IMAGE_GEN_MODEL` | worker, optional: the image model; the default is `gemini-2.5-flash-image` |
| `IMAGE_GEN_PROVIDER` | api + worker, optional and kept for older servers: the team's default AI photo provider until one is chosen on Cài đặt › AI và nguồn tư liệu (`gemini` or `cloudflare`; any other value means `gemini`). Unset: Cloudflare when it is set up, else Gemini |
| `IMAGE_GEN_CF_API_KEY` | api + worker: Cloudflare Workers AI API token; a token pasted on Cài đặt › AI và nguồn tư liệu wins over it |
| `IMAGE_GEN_CF_ACCOUNT_ID` | api + worker: the Cloudflare account ID (dashboard, top right; not a secret), needed with `cloudflare`. Without it on the api, Cài đặt › AI và nguồn tư liệu shows Cloudflare as not set up even with a pasted token |
| `IMAGE_GEN_CF_MODEL` | worker, optional: the Workers AI model; the default is `@cf/black-forest-labs/flux-1-schnell` |
| `IMAGE_INPAINT_CF_MODEL` | worker, optional: the Workers AI inpainting model of "Sửa ảnh" › "Xóa vùng" with Cloudflare (same token and account); the default is `@cf/runwayml/stable-diffusion-v1-5-inpainting` |
| `TEXT_DETECT_MODEL_PATH` | worker: PP-OCRv4's text detector (ONNX) of "Sửa ảnh" › "Tìm chữ/logo tự động". Set by [api/Dockerfile.worker](../api/Dockerfile.worker) to the file it bakes in (`/opt/lama/text_detect.onnx`); nothing to set on Coolify. Empty or missing: the job fails and the member draws the boxes by hand |
| `LAMA_MODEL_PATH` | worker: the LaMa ONNX model of "Sửa ảnh" › "Xóa vùng" (free, on the worker's CPU). Set by [api/Dockerfile.worker](../api/Dockerfile.worker) to the file it bakes in (`/opt/lama/lama_fp32.onnx`); nothing to set on Coolify. Empty or missing: a LaMa job fails and says to pick Cloudflare |
| `ELEVENLABS_VOICE_ID`, `ELEVENLABS_MODEL` | api and worker, optional, same values on both (the api recognizes made narration and the MP4 fingerprint by them): the voice (default "Adam", `pNInz6obpgDQGcFmaJgB`) and model (default `eleven_v3`); changing either re-makes every narration on the next render |
| `TIKTOK_VIDEO_LIST` | api: `1` once TikTok has approved the developer app's `video.list` scope; "Kết nối TikTok" then asks for it, and the worker reads the views of TikTok videos on accounts connected with it (Bài đăng). Leave empty before the approval: asking for a scope not approved makes every connection fail. Accounts connected before it is set must connect again to grant it |
| `YOUTUBE_API_KEY` | worker (and api, for a pasted YouTube link's time and length): a YouTube Data API v3 key from Google Cloud, the team's, no OAuth. The worker reads YouTube Shorts' views with it, 50 per call (1 quota unit of the free 10.000 a day). Empty: YouTube posts are recorded but not read |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | api + worker: the team's Google Cloud OAuth client (Web application, YouTube Data API v3 enabled), the app's identity and not a member's; members connect their own YouTube channels with "Kết nối YouTube" on Quản lý kênh and upload videos to them private ([decision](decisions/2026-11-17-youtube-private-upload.md)). Its Authorized redirect URI must be exactly `https://<web domain>/api/youtube/oauth/callback` (fixed in `youtube_upload.REDIRECT_URI`). An unaudited project keeps every upload private; a client in "Testing" ends refresh tokens after 7 days. Empty: "Kết nối YouTube" says they are missing |
| `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET` | api + worker: the TikTok developer app's Client Key and Secret (Login Kit + Content Posting API), the app's identity and not a member's; members connect their own TikTok accounts on Cấu hình › Tài khoản affiliate. Empty: "Kết nối TikTok" says they are missing. To record the review demo, put the Sandbox's own key and secret here (and add the target TikTok account to the Sandbox), then restart api + worker. The Redirect URI registered on the app must be exactly `https://<web domain>/api/tiktok/oauth/callback` (fixed in `tiktok.REDIRECT_URI`) |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | api and worker, optional: the key file of the team's Google service account, for "Đồng bộ sheet" ([setup](#google-sheet-sync)); the file's JSON in base64 (or the JSON itself on one line). Empty: the screen says it is not set up |
| `API_URL` | web: target of the `/api/*` rewrite, read by `next dev` and `next build` from the repo-root `.env`; in production the GitHub variable |

Only tests and E2E set these, to reach the local fake Claude, Pixabay, ElevenLabs, Gemini and Cloudflare Workers AI
([api/scripts/fake_services.py](../api/scripts/fake_services.py)): `ANTHROPIC_BASE_URL`,
`PIXABAY_API_URL`, `ELEVENLABS_API_URL`, `VIENEU_API_URL` (default `https://api.vieneu.io/api`; the fakes also empty `VIENEU_API_KEY`), `GOOGLE_TTS_API_URL` (default `https://texttospeech.googleapis.com`; the fakes also empty `GOOGLE_TTS_API_KEY`), `IMAGE_GEN_API_URL` (also where Gemini narration is asked for), `IMAGE_GEN_CF_API_URL`, `FACEBOOK_API_URL`,
`GOOGLE_SHEETS_API_URL` (default `https://sheets.googleapis.com`; the fakes also set a made-up `GOOGLE_SERVICE_ACCOUNT_JSON` whose `token_uri` is the fake), `SHOPEE_AFFILIATE_API_URL`, `TIKTOK_API_URL` (TikTok's Login Kit and Content Posting API; default `https://open.tiktokapis.com`), `YOUTUBE_API_URL` (default `https://www.googleapis.com/youtube/v3`; the fakes also set a fake `YOUTUBE_API_KEY`), `GOOGLE_OAUTH_URL` (Google's token and revoke endpoints; default `https://oauth2.googleapis.com`), `YOUTUBE_UPLOAD_URL` (default `https://www.googleapis.com/upload/youtube/v3`), `INSTAGRAM_UPLOAD_URL` (where an Instagram Reel's file is sent; default `https://rupload.facebook.com/ig-api-upload/<Graph version>`), `TIKTOK_OEMBED_URL` and `YOUTUBE_OEMBED_URL` (what a pasted post link on "Bài đăng" is read with; defaults `https://www.tiktok.com/oembed` and `https://www.youtube.com/oembed`, no key), `SHOPEE_SHORT_LINK_URL` (where a pasted s.shopee.vn link is asked for its redirect; Shopee's keys are each member's, pasted on Cấu hình › Tài khoản affiliate, so there is no
Shopee key in `.env`; the fakes also
set `IMAGE_GEN_CF_ACCOUNT_ID=test-account` and a fake `IMAGE_GEN_CF_API_KEY`, so with `IMAGE_GEN_PROVIDER` unset Cloudflare is
the default; Gemini and Cloudflare tests set `IMAGE_GEN_PROVIDER` themselves). The Graph API version (Facebook and Instagram) is `config.GRAPH_VERSION`; change it there when Meta retires it. `JOB_TIMEOUT_SECONDS` (the job time limit) is lowered only in tests.

## Google Sheet sync

"Đồng bộ sheet" reads each member's private Google Sheet with one **service account** of the team
([decision](decisions/2026-11-30-sheet-sync.md)). The owner sets it up once, by hand:

1. In Google Cloud Console make a project, enable **Google Sheets API**, create a service account (no roles) and a
   **JSON key** for it.
2. Turn the key file into one line of base64. In PowerShell:
   `[Convert]::ToBase64String([IO.File]::ReadAllBytes("key.json")) | Set-Clipboard`. On macOS or Linux:
   `base64 < key.json | tr -d '\n'`.
3. Paste it as `GOOGLE_SERVICE_ACCOUNT_JSON` into **both** the api and the worker in Coolify, then redeploy both. Never
   send the key in a chat or commit it; a leaked key is deleted on its "Keys" tab and replaced.
4. Each member shares their sheet with the account's address (shown on the screen) as **Viewer**, and connects it on
   Affiliate › Sản phẩm › Đồng bộ sheet.

## Telegram

One bot does two things ([group](decisions/2026-11-26-whats-new.md),
[private](decisions/2026-11-26-telegram-private.md)): after each deploy the CI posts what it brought to the team's
shared group, and the api and worker message each member privately about their own work (videos waiting for review
with Duyệt / Bỏ buttons, failed jobs, broken connections, a morning reminder). The shared group only ever gets team-wide
news. Set up once by the owner:

1. In Telegram, open **@BotFather**, send `/newbot`, give a name and a username ending in `bot`; it answers with the
   bot's token. Keep it secret. `/setjoingroups` › the bot › Enable lets it be added to groups.
2. Create the team's group (**New Group**, not a channel) and add the bot (it only sends, so it needs no admin rights).
3. The group's chat id: type `/chatid@<bot username>` in the group (the bot's privacy mode, shown as "has no access to
   messages", passes it only commands addressed to it) and the bot answers it (once the api runs with the token and a
   member has pressed "Kết nối Telegram", which sets the bot's webhook). Before that, send `/start@<bot username>` in the group, open
   `https://api.telegram.org/bot<TOKEN>/getUpdates` and read `"chat":{"id":-100…}` (this works only while no webhook is
   set; if the list is empty, remove and re-add the bot, send again).
4. In the repo's Settings › Secrets and variables › Actions: secrets `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`;
   optionally the variable `WEB_URL` (the web app's address) for the "Xem trong app" link.
5. On Coolify, the same `TELEGRAM_BOT_TOKEN` as an environment variable of the api and the worker (and
   `TELEGRAM_CHAT_ID` too, for the group's daily summary), then redeploy them.
   `ALLOWED_ORIGINS` must hold the web's https address: Telegram's webhook goes there (`/api/telegram/webhook`, proxied to
   the api like every `/api` path).
6. Optionally, in @BotFather › the bot › Edit Info, a picture and a description. The "/" command menu is set by the
   api itself (`setMyCommands`) when the webhook is set.
7. Each member opens Cài đặt › Thông báo Telegram, presses **Kết nối Telegram**, then **Start** in Telegram.

Without the secrets the CI step sends nothing and passes; without the api's token the private messages are off and the
settings page says so. A deploy with no `feat`/`fix`/`perf` change sends nothing to the group.

## Render machine

A member's own computer can render for the team, so the VPS only prepares jobs (narration, checks, files) and keeps
the web, the database and posting. Turn it on in **Cài đặt › Máy render** ("Render và cảnh động chạy trên máy
render"); while it is on, a render or a motion scene **waits until a machine takes it** (the owner's choice, no VPS
fallback): turn the switch off to have the VPS render again.

1. **Cài đặt › Máy render › Thêm máy**: name the computer and copy the command; the token is shown once.
2. On the computer (Windows), with FFmpeg (`winget install Gyan.FFmpeg`), Python 3.12 and, for motion scenes,
   Node 22 (`winget install OpenJS.NodeJS.LTS`), from the repository root:
   `powershell -ExecutionPolicy Bypass -File api\scripts\render-node.ps1 -Server https://<web-domain> -Token <token>`.
   The first run makes `api\.venv`, installs the api and the render core, and HyperFrames with GSAP in
   `%LOCALAPPDATA%\reels-hyperframes` (`-SkipMotion` leaves them out). It then waits for jobs; Ctrl+C stops it.
3. The machine shows "Đang chạy" on the page while it asks for jobs (every 5 s). A job it took and stopped answering
   for 10 minutes goes back to the queue; deleting the machine revokes its token and gives its job back.

The machine talks only to `/api/node/...` over HTTPS with its token (no cookie, no database, no storage): it
downloads the job's bundle, renders with its own FFmpeg (and HyperFrames), measures QC and uploads the MP4 (under
95 MB, Cloudflare's limit). The motion markup is checked before it is stored (`motion.check_markup`); on a Windows
machine the render's Chrome gets the proxy environment variables but not the Docker image's `--proxy-server`
wrapper, so that check is the main guard there.

## Operations

- **First account:** `python -m reels_api create-user` in `api/` (password typed hidden, twice);
  in production, run it in the Coolify terminal of the `api` container.
  After that, members add each other in the app.
- **Locked out** (forgotten password, everyone disabled): run the same command with an existing
  email; after confirmation it sets a new password, re-enables the account, and signs out its old
  sessions. Sessions need no secret: they are random tokens stored hashed in Postgres.
- **Tags of the Già Mà Khỏe photos (once, 2026-11-11):** after the deploy that adds tags, the owner runs
  `python -m reels_api seed-media-tags --dry-run` in the Coolify terminal of the `api` container, reads the log,
  then runs it without `--dry-run`. It adds each photo's tags by file name and never twice, so running it again is
  harmless ([decision](decisions/2026-11-11-media-tags.md)).
- **Storage growth:** each video is about 10–30 MB, which is about 1–3 GB/month at 3 videos/day.
  Deleting a video removes its folder for good. The other cleanup is the worker's, off until `MEDIA_CLEANUP_ENABLED`
  is set: between 02:00 and 06:00 Vietnam time, 25 videos a round, it deletes the media files of a video posted more than
  `MEDIA_CLEANUP_DAYS` days ago and keeps its MP4s and thumbnail ([decision](decisions/2026-11-27-media-cleanup.md));
  `python -m reels_api media-cleanup` shows what is due (add `--apply` to delete) and is how to try it first.
  `python -m reels_api storage-report` (read only; run it in the `api` container's terminal by the owner) prints the
  video files' size by kind, by how long ago the video was last posted, the folders whose video is gone, and how
  much a 30/60-day cleanup could free ([brief](specs/video-media-retention/brief.md), step 1).
- **Worker:** its log (Coolify Logs of the worker app) shows `Worker lock acquired` once it takes
  jobs, one line per Claude call with token counts, and every job failure with its detail. A worker
  that starts while the database is unreachable waits and logs `Database unavailable`; once it holds
  the lock, losing the database or its lock connection makes it exit, and Coolify restarts it.
- **Production data on a dev machine:** `docker/pull-prod-db.sh <ssh-target> <postgres-container>`
  (bash; on Windows use Git Bash or WSL) dumps the production database over SSH (read only) into
  `data/prod-dumps/` and, after you type `reels` to confirm, replaces the local dev database
  `reels` with it; `--yes` skips the question. The container name is the end of the URL of Reels
  Studio's PostgreSQL resource in Coolify (`.../database/<container>`), not `coolify-db`: a dump
  without the `alembic_version` and `jobs` tables is deleted and the local database is left alone.
  Then run `alembic upgrade head` in `api/`. The copy has production's accounts and passwords;
  it cancels production's unfinished jobs; saved API keys and Fanpage tokens show as unreadable,
  because their key file stays in production's storage folder; video files and images are not
  copied. Only a person runs it, never an agent. The dump holds real member data: keep it on your
  machine.
- **Stuck or failed jobs** need no server action: jobs over the time limit are killed automatically
  (see [architecture.md](architecture.md#video-pipeline)),
  and members retry failed jobs from the video page. `/jobs` lists every job with its error and
  Claude call count.

Not yet defined: monitoring. Postgres backups use Coolify Scheduled Backups on the database
resource.
