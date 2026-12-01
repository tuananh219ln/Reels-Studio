import os
from pathlib import Path

# api/src/reels_api/config.py -> the repo root holds .env (same file the worker reads)
DOTENV_PATH = Path(__file__).resolve().parents[3] / ".env"

DEFAULT_ALLOWED_ORIGINS = "http://localhost:3000"


class ConfigError(Exception):
    pass


def read_env(name: str) -> str:
    """A real environment variable wins over .env, even when it is set to an empty string
    (same rule as worker/src/reels_render/env.py)."""
    if name in os.environ:
        return os.environ[name].strip()
    return _read_dotenv(DOTENV_PATH).get(name, "")


def _read_dotenv(path: Path) -> dict[str, str]:
    try:
        # utf-8-sig drops the BOM that PowerShell's Out-File writes.
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return {}
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("export "):
            line = line.removeprefix("export ").lstrip()
        name, separator, value = line.partition("=")
        if not separator or line.startswith("#"):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[name.strip()] = value
    return values


def database_url() -> str:
    url = read_env("DATABASE_URL")
    if not url:
        raise ConfigError("Chưa cấu hình DATABASE_URL: chép .env.example thành .env ở thư mục gốc repo")
    # Coolify shows Postgres URLs without a driver; the app always talks to Postgres through psycopg 3.
    for scheme in ("postgres://", "postgresql://"):
        if url.startswith(scheme):
            return "postgresql+psycopg://" + url.removeprefix(scheme)
    return url


def allowed_origins() -> frozenset[str]:
    raw = read_env("ALLOWED_ORIGINS") or DEFAULT_ALLOWED_ORIGINS
    return frozenset(origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip())


def cookie_secure() -> bool:
    """Production serves the app over HTTPS only, so the session cookie gets the Secure flag there."""
    return read_env("COOKIE_SECURE").lower() in {"1", "true", "yes"}


def storage_dir() -> Path:
    """Root of uploaded and generated files; shared by the api and the worker (one volume in production)."""
    raw = read_env("STORAGE_DIR")
    return Path(raw) if raw else DOTENV_PATH.parent / "data" / "storage"


def media_cleanup_enabled() -> bool:
    """Deleting a posted video's media files after `media_cleanup_days()` (docs/decisions/2026-11-27-media-cleanup.md)."""
    return read_env("MEDIA_CLEANUP_ENABLED").lower() in {"1", "true", "yes"}


def media_cleanup_days() -> int:
    raw = read_env("MEDIA_CLEANUP_DAYS")
    return int(raw) if raw.isdigit() and int(raw) >= 7 else 30


# Replies to visitors' comments (comment_replies.py), per Page: how many an hour, the seconds between two, and how many
# an hour may carry the same link. Facebook publishes no figure; these are a careful guess.
def comment_replies_per_hour() -> int:
    raw = read_env("COMMENT_REPLIES_PER_HOUR")
    return int(raw) if raw.isdigit() and int(raw) >= 1 else 30


def comment_reply_gap_seconds() -> int:
    raw = read_env("COMMENT_REPLY_GAP_SECONDS")
    return int(raw) if raw.isdigit() else 10


def comment_reply_link_repeats() -> int:
    raw = read_env("COMMENT_REPLY_LINK_REPEATS")
    return int(raw) if raw.isdigit() and int(raw) >= 1 else 5


def pixabay_key() -> str:
    return read_env("PIXABAY_API_KEY")


def pixabay_api_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return read_env("PIXABAY_API_URL") or "https://pixabay.com/api/"


def pexels_key() -> str:
    return read_env("PEXELS_API_KEY")


def pexels_api_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return (read_env("PEXELS_API_URL") or "https://api.pexels.com").rstrip("/")


def openverse_api_url() -> str:
    # No key needed: Openverse answers anonymous calls. Overridable only so tests and E2E can point
    # at a local fake; production uses the default.
    return (read_env("OPENVERSE_API_URL") or "https://api.openverse.org").rstrip("/")


def openverse_client_id() -> str:
    return read_env("OPENVERSE_CLIENT_ID")


def openverse_client_secret() -> str:
    return read_env("OPENVERSE_CLIENT_SECRET")


def wikimedia_api_url() -> str:
    # No key needed. Overridable only so tests and E2E can point at a local fake; production uses the default.
    return read_env("WIKIMEDIA_API_URL") or "https://commons.wikimedia.org/w/api.php"


def unsplash_api_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return (read_env("UNSPLASH_API_URL") or "https://api.unsplash.com").rstrip("/")


def image_gen_api_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return (read_env("IMAGE_GEN_API_URL") or "https://generativelanguage.googleapis.com").rstrip("/")


def image_gen_model() -> str:
    # Gemini image generation via Google AI Studio (owner's choice, 2026-10-31).
    return read_env("IMAGE_GEN_MODEL") or "gemini-2.5-flash-image"


def image_gen_cf_api_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return (read_env("IMAGE_GEN_CF_API_URL") or "https://api.cloudflare.com/client/v4").rstrip("/")


def image_gen_cf_account_id() -> str:
    # The Cloudflare account's ID (not a secret), shown on the dashboard.
    return read_env("IMAGE_GEN_CF_ACCOUNT_ID")


def image_gen_cf_model() -> str:
    return read_env("IMAGE_GEN_CF_MODEL") or "@cf/black-forest-labs/flux-1-schnell"


def image_inpaint_cf_model() -> str:
    # "Sửa ảnh" › "Xóa vùng" with Cloudflare (image_edit.py): an inpainting model, on the same account and token.
    return read_env("IMAGE_INPAINT_CF_MODEL") or "@cf/runwayml/stable-diffusion-v1-5-inpainting"


def lama_model_path() -> str:
    # "Sửa ảnh" › "Xóa vùng" on the worker itself (image_edit.py): LaMa as ONNX, baked into the worker image.
    return read_env("LAMA_MODEL_PATH")


def text_detect_model_path() -> str:
    # "Sửa ảnh" › "Tìm chữ/logo tự động" (image_edit.find_marks): PP-OCRv4's text detector as ONNX, in the worker image.
    return read_env("TEXT_DETECT_MODEL_PATH")


def claude_model() -> str:
    return read_env("CLAUDE_MODEL") or "claude-sonnet-5-5"


# ElevenLabs "Adam", a premade voice every account has.
DEFAULT_VOICE_ID = "pNInz6obpgDQGcFmaJgB"


# The Graph API version for Facebook and Instagram; change it here when Meta retires it.
GRAPH_VERSION = "v26.0"


def facebook_api_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return (read_env("FACEBOOK_API_URL") or f"https://graph.facebook.com/{GRAPH_VERSION}").rstrip("/")


def instagram_video_base_url() -> str:
    # The public https address Instagram fetches a Reel's MP4 from (`video_url`). `INSTAGRAM_VIDEO_BASE_URL` wins;
    # else the first https origin of ALLOWED_ORIGINS (the web domain); "" when there is none (local dev: the file is
    # then sent by resumable upload instead).
    url = read_env("INSTAGRAM_VIDEO_BASE_URL").rstrip("/")
    if url:
        return url
    return next((origin for origin in sorted(allowed_origins()) if origin.startswith("https://")), "")


def instagram_upload_url() -> str:
    # Where an Instagram Reel's file is sent (resumable upload, by container id). Overridable only so tests and E2E can
    # point at a local fake; production uses the default.
    url = read_env("INSTAGRAM_UPLOAD_URL") or f"https://rupload.facebook.com/ig-api-upload/{GRAPH_VERSION}"
    return url.rstrip("/")


def shopee_affiliate_api_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return (read_env("SHOPEE_AFFILIATE_API_URL") or "https://open-api.affiliate.shopee.vn/graphql").rstrip("/")


def shopee_short_link_url() -> str:
    # Where a pasted short link (s.shopee.vn/<code>) is asked for its redirect. Overridable only so tests and E2E can
    # point at a local fake; production uses the default.
    return (read_env("SHOPEE_SHORT_LINK_URL") or "https://s.shopee.vn").rstrip("/")


def tiktok_video_list() -> bool:
    """TIKTOK_VIDEO_LIST=1 once TikTok has approved the app's `video.list` scope: "Kết nối TikTok" asks for it, so a
    connected account's views are read. Asking for a scope not approved fails every connection."""
    return (read_env("TIKTOK_VIDEO_LIST") or "").strip().lower() in ("1", "true", "yes")


def youtube_api_key() -> str | None:
    """The YouTube Data API key: YouTube posts' views and times are read with it; without it they are not read."""
    return read_env("YOUTUBE_API_KEY") or None


def youtube_api_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return (read_env("YOUTUBE_API_URL") or "https://www.googleapis.com/youtube/v3").rstrip("/")


def google_client_id() -> str:
    # The team's Google Cloud OAuth client ("Kết nối YouTube" and uploading Shorts as private), not a member's.
    return read_env("GOOGLE_CLIENT_ID")


def google_client_secret() -> str:
    return read_env("GOOGLE_CLIENT_SECRET")


def google_oauth_url() -> str:
    # Google's token and revoke endpoints. Overridable only so tests and E2E can point at a local fake.
    return (read_env("GOOGLE_OAUTH_URL") or "https://oauth2.googleapis.com").rstrip("/")


def google_service_account_json() -> str:
    # The key file of the team's Google service account, which members share their product sheets with (read only):
    # the file's JSON, or the same in base64 so it fits on one line. Empty: "Đồng bộ sheet" says it is not set up.
    return read_env("GOOGLE_SERVICE_ACCOUNT_JSON")


def google_sheets_api_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return (read_env("GOOGLE_SHEETS_API_URL") or "https://sheets.googleapis.com").rstrip("/")


def youtube_upload_url() -> str:
    # YouTube's resumable upload endpoint. Overridable only so tests and E2E can point at a local fake.
    return (read_env("YOUTUBE_UPLOAD_URL") or "https://www.googleapis.com/upload/youtube/v3").rstrip("/")


def tiktok_oembed_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return read_env("TIKTOK_OEMBED_URL") or "https://www.tiktok.com/oembed"


def youtube_oembed_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return read_env("YOUTUBE_OEMBED_URL") or "https://www.youtube.com/oembed"


def tiktok_api_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return (read_env("TIKTOK_API_URL") or "https://open.tiktokapis.com").rstrip("/")


def tiktok_client_key() -> str:
    # The TikTok developer app's own identity (Login Kit + Content Posting API), not a member's: one for the team.
    # The Sandbox has a key and secret of its own, set in these same two variables while recording the demo.
    return read_env("TIKTOK_CLIENT_KEY")


def tiktok_client_secret() -> str:
    return read_env("TIKTOK_CLIENT_SECRET")


def elevenlabs_api_url() -> str:
    # Overridable only so tests and E2E can point at a local fake; production uses the default.
    return (read_env("ELEVENLABS_API_URL") or "https://api.elevenlabs.io").rstrip("/")


def vieneu_api_url() -> str:
    # VieNeu's cloud API, the voices whose id starts with "vieneu:" (tts.py). Overridable only so tests and E2E can
    # point at a local fake; production uses the default.
    return (read_env("VIENEU_API_URL") or "https://api.vieneu.io/api").rstrip("/")


def google_tts_api_url() -> str:
    # Google Cloud Text-to-Speech, the voices whose id starts with "google:" (tts.py). Overridable only so tests and
    # E2E can point it at the fake services.
    return (read_env("GOOGLE_TTS_API_URL") or "https://texttospeech.googleapis.com").rstrip("/")


def voice_id() -> str:
    return read_env("ELEVENLABS_VOICE_ID") or DEFAULT_VOICE_ID


def voice_model() -> str:
    # eleven_multilingual_v2 does not speak Vietnamese; v3 and the v2.5 models do.
    return read_env("ELEVENLABS_MODEL") or "eleven_v3"


def telegram_bot_token() -> str:
    # The team's bot (the one that posts "Có gì mới" to the group): private messages to members (telegram.py). Empty
    # turns them off.
    return read_env("TELEGRAM_BOT_TOKEN")


def telegram_api_url() -> str:
    # Tests point it at api/scripts/fake_services.py.
    return (read_env("TELEGRAM_API_URL") or "https://api.telegram.org").rstrip("/")


def web_url() -> str:
    # The web app's address, for links in messages and Telegram's webhook: the first https origin of ALLOWED_ORIGINS,
    # else the first origin (local dev).
    origins = sorted(allowed_origins())
    return next((origin for origin in origins if origin.startswith("https://")), origins[0] if origins else "")


def telegram_group_chat_id() -> str:
    # The team's shared group (the same id as the CI's secret): the bot's daily summary. Empty: none is sent.
    return read_env("TELEGRAM_CHAT_ID")
