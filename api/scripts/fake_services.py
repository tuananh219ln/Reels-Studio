"""Local stand-ins for the Claude Messages API, an OpenAI-compatible chat API, the stock sources (Pixabay, Pexels, Openverse),
ElevenLabs, VieNeu and Google Cloud TTS, Gemini and Cloudflare Workers AI image generation, Facebook Reels, Shopee Affiliate and TikTok
(Login Kit, Content Posting API), for pytest and E2E.

The app reaches them only through ANTHROPIC_BASE_URL, PIXABAY_API_URL, PEXELS_API_URL,
OPENVERSE_API_URL, ELEVENLABS_API_URL, VIENEU_API_URL, GOOGLE_TTS_API_URL, IMAGE_GEN_API_URL, IMAGE_GEN_CF_API_URL, FACEBOOK_API_URL,
SHOPEE_AFFILIATE_API_URL, SHOPEE_SHORT_LINK_URL and TIKTOK_API_URL,
so production code has no test switches. The OpenAI-compatible API (at <url>/openai/v1) is reached the way a
member sets any provider up, through its base URL on /settings/ai. Run `python fake_services.py <port>` for E2E; pytest starts FakeServices in a thread.
"""

import base64
import functools
import hashlib
import io
import json
import math
import re
import struct
import subprocess
import sys
import threading
import time
import urllib.parse
import wave
from datetime import UTC, date, datetime, timedelta, timezone
from email import policy as email_policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from PIL import Image

PIXABAY_KEY = "fake-pixabay-key"
PEXELS_KEY = "fake-pexels-key"
OPENVERSE_CLIENT_ID = "fake-openverse-client"
OPENVERSE_CLIENT_SECRET = "fake-openverse-secret"
OPENVERSE_TOKEN = "fake-openverse-token"
UNSPLASH_KEY = "fake-unsplash-key"
ELEVENLABS_KEY = "fake-elevenlabs-key"
# Not in env(): VieNeu voices are offered only once a key is set, so tests set this one themselves.
VIENEU_KEY = "vn_test_fake-vieneu-key"
GOOGLE_TTS_KEY = "AIzaFakeGoogleTextToSpeechKey0000"  # same: Google voices are offered only once a key is set
IMAGE_GEN_KEY = "fake-image-gen-key"
IMAGE_GEN_CF_KEY = "fake-cloudflare-token"
# What the fake inpainting model paints, so a test sees exactly which pixels it changed.
CF_INPAINT_COLOR = (255, 0, 255)
OPENAI_KEY = "fake-openai-key"
OPENAI_MODELS = ["fake-gpt-mini", "models/fake-gemini-flash"]
FACEBOOK_PAGE = "1234567"
FACEBOOK_TOKEN = "fake-facebook-token"  # the Page's own token, the only one that can post
# What Facebook answers for a reel it no longer has: not a 404, but the same 400 as for one the token may not read.
GONE = (
    400,
    {
        "error": {
            "message": "Unsupported get request. Object with ID does not exist, cannot be loaded due to missing "
            "permissions, or does not support this operation",
            "code": 100,
            "error_subcode": 33,
        }
    },
)
FACEBOOK_USER_TOKEN = "fake-facebook-user-token"  # manages the Page, gets the Page's token from /me/accounts
INSTAGRAM_USER = "17841400000000001"  # the Instagram Business account linked to FACEBOOK_PAGE
INSTAGRAM_USERNAME = "duongsinh.ig"
SHOPEE_APP_ID = "1000001"
SHOPEE_SECRET = "fake-shopee-secret"
SHEET_ROBOT = "reels-sheet-reader@test-project.iam.gserviceaccount.com"
SHEET_TOKEN = "fake-sheet-token"


@functools.cache
def _sheet_key() -> rsa.RSAPrivateKey:
    """One RSA key for the whole run: making one takes a moment."""
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


YOUTUBE_KEY = "fake-youtube-key"
TIKTOK_CLIENT_KEY = "fake-tiktok-client-key"
TIKTOK_CLIENT_SECRET = "fake-tiktok-client-secret"
TIKTOK_CODE = "fake-tiktok-code"  # the code TikTok's authorize page sends back for TIKTOK_OPEN_ID
TIKTOK_OPEN_ID = "tt-open-an"
GOOGLE_CLIENT_ID = "fake-google-client-id"
GOOGLE_CLIENT_SECRET = "fake-google-client-secret"
GOOGLE_CODE = "fake-google-code"  # the code Google's consent page sends back for YOUTUBE_CHANNEL_ID
YOUTUBE_CHANNEL_ID = "UCfakeAnNgonSongKhoe0001"
# What /v2/user/info/ reads with user.info.basic; username, bio and stats need other scopes.
TIKTOK_BASIC_FIELDS = {"open_id", "union_id", "avatar_url", "avatar_url_100", "avatar_large_url", "display_name"}


def shopee_offer(item_id: int, name: str, **fields) -> dict:
    """A productOfferV2 node as Shopee sends it: numbers as strings, the rate as a fraction, times in seconds."""
    return {
        "itemId": item_id,
        "productName": name,
        "shopName": "Shop Sức Khỏe",
        "shopType": [1],
        "ratingStar": "4.9",
        "sales": 1500,
        "priceMin": "250000",
        "commissionRate": "0.08",
        "productLink": f"https://shopee.vn/product/1/{item_id}",
        "imageUrl": f"https://cf.shopee.vn/file/{item_id}",
        "periodEndTime": 0,
        **fields,
    }


def default_offers(keyword: str) -> list[dict]:
    """Three products per keyword: two meet the app's rules, the third has too few stars."""
    base = int(hashlib.sha1(keyword.encode()).hexdigest()[:6], 16) * 10
    return [
        shopee_offer(base + 1, f"{keyword} loại 1"),
        shopee_offer(base + 2, f"{keyword} loại 2", shopType=[2], priceMin="120000", commissionRate="0.05"),
        shopee_offer(base + 3, f"{keyword} loại 3", ratingStar="4.2"),
    ]


def script_json(topic: str, seconds: float = 4, scene_count: int = 5) -> dict:
    # (Vietnamese name, English stock term). Tofu's English term is empty on purpose: the suites
    # cover scenes whose script wrote no English terms and must fall back to the Vietnamese ones.
    foods = [
        ("Cá nhỏ", "small fried fish"),
        ("Sữa chua", "yogurt"),
        ("Đậu phụ", ""),
        ("Rau cải", "green vegetables"),
        ("Vừng đen", "black sesame seeds"),
        ("Tôm khô", "dried shrimp"),
        ("Hạnh nhân", "almonds"),
    ]
    return {
        "titles": [f"{n} MÓN TỐT CHO {topic.upper()}"[:60] for n in (5, 6, 7, 4, 3)],
        "title_keywords": ["món ăn giàu canxi"],
        "title_keywords_en": ["calcium rich food"],
        "title_image_prompt": "Calcium-rich Vietnamese dishes on one wooden table, top-down view",
        "title_voice": "Mời bạn xem đến cuối nhé",
        "scenes": [
            {
                "text": f"{food}\nGiàu *canxi*",
                "seconds": seconds,
                "voice": f"{food} giàu canxi",
                "keywords": [food.lower(), "món ăn"],
                "keywords_en": [english, "food"] if english else [],
                "image_prompt": f"A plate of {english or food} on a wooden table, close-up",
            }
            for food, english in foods[:scene_count]
        ],
        "caption": f"Caption về {topic}. " * 10,
        "hashtags": ["#a", "#b", "#c", "#d", "#e"],
        "affiliates": ["Sữa hạt canxi", "Vừng đen rang"],
        "pinned_comment": "Link sản phẩm ở đây nhé",
        "self_review": ['"chữa khỏi" → "tốt cho"'],
        "music_suggestions": ["Windy Hill", "Morning Coffee"],
    }


def analysis_json(frame_count: int) -> dict:
    return {
        "phan_tich": "Hook: câu hỏi gây tò mò ở giây đầu.\nCấu trúc: 3 món, mỗi món 3 giây.\nKêu gọi: lưu video.",
        "khung_hinh": [f"Khung {n}: bát cháo trên bàn gỗ" for n in range(1, frame_count + 1)],
    }


def learned_json(topic: str, seconds: float = 4, with_analysis: bool = False) -> dict:
    """A script learned from a sample video: the title and the first two scenes show stretches of the sample."""
    script = script_json(topic, seconds)
    script["title_clip"] = {"tu": 0, "den": 3}
    for index, scene in enumerate(script["scenes"]):
        scene["clip"] = {"tu": 1 + index, "den": 4 + index} if index < 2 else None
    if with_analysis:
        script["phan_tich"] = "Hook: câu hỏi ở giây đầu.\nNhịp: đổi cảnh mỗi 3 giây."
    return script


PAIN_GROUPS = ["Huyết áp và tim mạch", "Đường huyết", "Xương khớp", "Mất ngủ", "Tiêu hóa và gan", "Da và tóc"]


def revise_json(prompt: str) -> dict:
    """ "Nhờ AI sửa": the first note's scene gets a new on-screen text and a layer at its second; every note an answer."""
    notes = re.findall(r"^- Góp ý (\d+) \[[^\]]+\] (Cảnh tiêu đề|Cảnh (\d+)):", prompt, flags=re.MULTILINE)
    scene = int(notes[0][2]) if notes and notes[0][2] else 1
    return {
        "changes": [{"scene": scene, "text": "Đã sửa\n*theo góp ý*"}],
        "layers": [{"scene": scene, "start": 0.2, "seconds": 2, "text": "GIẢM *50%*"}],
        "replies": [{"note": int(number), "reply": f"Đã sửa theo góp ý {number}."} for number, _, _ in notes],
    }


def article_json(topic: str) -> dict:
    """An article caption ("Bài viết", articles.output_format) about `topic`."""
    return {
        "hook": f"Bạn có đang hiểu sai về {topic}?",
        "body": "Nhiều người làm theo thói quen.\nThật ra chỉ cần đổi một chút.\nCơ thể sẽ nhẹ nhàng hơn.",
        "note": "Ai đang có bệnh nền thì hỏi bác sĩ trước khi đổi thói quen nhé.",
        "question": "Bạn đã thử cách này chưa?",
        "hashtags": ["#suckhoe", "#meovat"],
        "pinned_comment": "Bạn làm cách này lâu chưa, kể mình nghe với!",
        "affiliates": ["bình giữ nhiệt"],
    }


def buildpc_json(prompt: str) -> dict:
    """The narration of a Build PC episode: one line per scene listed under "CÁC CẢNH"."""
    block = prompt.split("CÁC CẢNH (mỗi cảnh một lời đọc, theo thứ tự):\n", 1)[-1].split("\n\n", 1)[0]
    scene_ids = re.findall(r"^- (\w+):", block, re.MULTILINE)
    return {
        "voices": {scene_id: f"Lời đọc giả của cảnh {scene_id}." for scene_id in scene_ids},
        "caption": "🔥 SĂN SALE BUILD PC | Caption giả\n\n#SanSale #BuildPC",
        "hashtags": ["#SanSale", "#BuildPC", "#Shopee", "#PC"],
        "titles": ["Săn sale 1 món PC", "Món PC hôm nay giá thế nào", "Build PC 8 tập"],
    }


def split_json(prompt: str) -> dict:
    """ "Chia cảnh từ lời đọc": the transcript's first line as the title, each following line a scene, word for word."""
    spoken = prompt.split("<loi-doc>", 1)[1].split("</loi-doc>", 1)[0]
    first, *rest = [line.strip() for line in spoken.split("\n") if line.strip()]

    def scene(voice: str, text: str) -> dict:
        return {"text": text, "voice": voice, "keywords": ["rau xanh", "green vegetables"]}

    return {
        "title": scene(first, "Chia *tự động*"),
        "scenes": [scene(line, f"{number}. MÓN {number}\n*Dễ làm*") for number, line in enumerate(rest or [first], 1)],
        "warnings": ["Không chắc một từ, hãy nghe lại"],
    }


def text_looks_json() -> dict:
    """ "AI gợi ý" of a group's "Chữ & phụ đề": three looks, one of them with a value the app refuses."""
    return {
        "options": [
            {
                "name": "Ấm áp dễ đọc",
                "reason": "Hộp trắng chữ to, hợp người lớn tuổi.",
                "look": {"text_style": "white", "text_size": "large", "text_case": "keep", "captions": "phrase"},
            },
            {
                "name": "Nổi bật",
                "reason": "Hộp đỏ, tô vàng từng từ.",
                "look": {"text_style": "red", "accent_color": "#FFD400", "captions": "word"},
            },
            {"name": "Tối giản", "reason": "Chữ viền không hộp.", "look": {"text_style": "none", "text_size": "huge"}},
        ]
    }


def plan_json(first: int, last: int, per_day: int = 4) -> dict:
    """A 30-day plan answer for days `first` to `last`, every topic different."""
    return {
        "days": [
            {
                "day": day,
                "ideas": [
                    {
                        "topic": f"{5 + 2 * (n % 2)} món tốt cho sức khỏe ngày {day} ý {n}",
                        "pain_group": PAIN_GROUPS[(day + n) % len(PAIN_GROUPS)],
                        "pain": f"Nỗi đau ngày {day} ý {n}",
                        "hook": f"Hook ngày {day} ý {n}",
                    }
                    for n in range(1, per_day + 1)
                ],
            }
            for day in range(first, last + 1)
        ]
    }


# A reel's numbers when a test sets none: what a fresh, ordinary reel gives.
DEFAULT_ARTICLE_NUMBERS = {"reach": 400, "shares": 2, "comments": 6, "reactions": 30}
DEFAULT_REEL_NUMBERS = {
    "views": 1200,
    "shares": 3,
    "comments": 5,
    "reactions": 40,
    "plays": 1000,
    "replays": 200,
    "reach": 900,
    "avg_watch_ms": 8400,
    "view_time_ms": 10080000,
    "followers": 4,
    "retention": {
        str(index): share for index, share in enumerate((1, 0.82, 0.7, 0.6, 0.52, 0.45, 0.4, 0.36, 0.33, 0.3))
    },
}


class FakeServices:
    def __init__(self, port: int = 0):
        self.lock = threading.Lock()
        # The web's changelog.json ("Có gì mới", written by the deploy); None answers 404 as before the first deploy.
        self.changelog: dict | None = None
        # The Telegram Bot API (telegram.py): each call as (method, fields), a multipart file as its size in "_file".
        # A chat id in `telegram_blocked` answers 403, as a member who blocked the bot.
        self.telegram_calls: list[tuple[str, dict]] = []
        self.telegram_blocked: set[int] = set()
        self.claude_replies: list[object] = []  # str (raw text) or dict (JSON); empty: a valid script
        self.claude_hang = False
        self.claude_prompts: list[str] = []
        # How many images each LLM request carried, in step with claude_prompts ("Từ video mẫu" sends stills).
        self.claude_image_counts: list[int] = []
        # ElevenLabs Speech-to-Text: what it says it heard, and the files it was sent.
        # ok | quota | no_permission (a key made without the speech_to_text permission, as ElevenLabs answers it)
        self.stt_mode = "ok"
        self.stt_words: list[dict] = [
            {"text": "Ba", "start": 0.2, "end": 0.4, "type": "word"},
            {"text": "món", "start": 0.4, "end": 0.6, "type": "word"},
            {"text": "ăn", "start": 0.6, "end": 0.8, "type": "word"},
            {"text": "sáng", "start": 0.8, "end": 1.0, "type": "word"},
            {"text": "tốt", "start": 1.0, "end": 1.2, "type": "word"},
            {"text": "cho", "start": 1.2, "end": 1.4, "type": "word"},
            {"text": "tim.", "start": 1.4, "end": 1.6, "type": "word"},
            {"text": "Món", "start": 3.1, "end": 3.3, "type": "word"},
            {"text": "đầu", "start": 3.3, "end": 3.5, "type": "word"},
            {"text": "tiên.", "start": 3.5, "end": 3.8, "type": "word"},
        ]
        self.stt_requests: list[dict] = []  # {"model_id", "bytes"}
        # The OpenAI-compatible chat shares claude_replies and claude_prompts; these record what only it sees.
        self.chat_requests: list[dict] = []  # {"model", "authorization"}
        self.chat_finish_reason = "stop"
        self.pixabay_mode = "ok"  # ok | empty | error500 | hang | rate_limit | cloudflare_block
        # name -> (imageWidth, imageHeight) of the original, sent with that result; others carry no size.
        self.pixabay_sizes: dict[str, tuple[int, int]] = {}
        # (source, query parameters) of every photo search, to check the filters each source was asked for.
        self.stock_searches: list[tuple[str, dict]] = []
        self.pixabay_results: dict[str, list[str]] = {}
        self.pixabay_queries: list[str] = []
        self.pexels_mode = "ok"  # ok | error500
        self.pexels_results: dict[str, list[str]] = {}
        self.pexels_queries: list[str] = []
        self.openverse_mode = "ok"  # ok | error500
        self.openverse_results: dict[str, list[dict]] = {}  # keyword -> [{"name", "license"}]
        self.openverse_queries: list[str] = []
        self.openverse_token_requests = 0
        self.openverse_authorized: list[bool] = []  # per search: did it carry the fake access token?
        self.wikimedia_mode = "ok"  # ok | error500 | rate_limit
        # keyword -> [{"name", "license", "artist", "attribution", "width", "height", "mime"}]; missing keys default.
        self.wikimedia_results: dict[str, list[dict]] = {}
        self.wikimedia_queries: list[str] = []  # the gsrsearch text as sent
        self.wikimedia_agents: list[str] = []  # the User-Agent of every Wikimedia search
        self.unsplash_mode = "ok"  # ok | error500 | rate_limit
        self.unsplash_results: dict[str, list[str]] = {}
        self.unsplash_queries: list[str] = []
        self.unsplash_downloads: list[str] = []  # names whose download_location was called, with the key
        self.image_downloads: list[str] = []
        self.clip_queries: list[tuple[str, str]] = []  # (source, keyword) of video clip searches
        self.clip_downloads: list[str] = []
        self._clip_bytes: bytes | None = None
        self.default_seconds = 4.0
        self.tts_mode = "ok"  # ok | quota | error500
        # Narration keys whose quota ran out, whatever the mode; a test adds more keys of a service by appending
        # "-" and anything to its fake key (valid_key), so it can tell which key a narration was read with.
        self.exhausted_keys: set[str] = set()
        self.tts_ok_count: int | None = None  # with a number, only that many requests succeed, then "quota"
        self.image_gen_mode = "ok"  # ok | quota | error500
        self.image_gen_ok_count: int | None = None  # with a number, only that many requests succeed, then "quota"
        self.image_gen_refused: list[str] = []  # a prompt containing one of these is safety-refused (200, no image)
        self.image_gen_prompts: list[str] = []
        # Cloudflare Workers AI, apart from Gemini's state.
        self.cf_image_gen_mode = "ok"  # ok | quota | error500
        self.cf_image_gen_ok_count: int | None = None  # with a number, only that many requests succeed, then "quota"
        # Cài đặt › Nguồn tư liệu's usage lines: ElevenLabs' subscription and Cloudflare's neurons today.
        self.elevenlabs_usage_mode = "ok"  # ok | no_permission
        self.elevenlabs_usage = {"tier": "creator", "character_count": 12_345, "character_limit": 100_000}
        self.cf_analytics_mode = "ok"  # ok | no_permission
        self.cf_neurons_today = 1234.5
        self.usage_requests: list[str] = []  # "elevenlabs" or "cloudflare:<date>", one per request
        self.cf_image_gen_refused: list[str] = []  # a prompt containing one of these is refused (200, success false)
        self.cf_image_gen_prompts: list[str] = []
        # Cloudflare's inpainting model ("Sửa ảnh" › "Xóa vùng"): each request's prompt and the sizes of the image and
        # mask it sent; it answers the PNG itself, all of it CF_INPAINT_COLOR.
        self.cf_inpaint_mode = "ok"  # ok | quota | error500
        self.cf_inpaint_requests: list[dict] = []
        # Gemini asked to edit a photo ("Sửa theo mô tả"): each request's words and the size of the photo it sent.
        self.image_edit_requests: list[dict] = []
        self.tts_requests: list[dict] = []  # {"voice_id", "text", "model_id", "language_code", "speed"}
        self.voice_list_requests = 0
        # VieNeu (OpenAI-compatible /v1/audio/speech): {"voice", "input", "model", "response_format", "authorization"}
        self.vieneu_requests: list[dict] = []
        self.vieneu_mode = "ok"  # ok | trial_limit | error500
        # Gemini TTS (/v1beta/interactions, the key that makes AI photos): {"voice", "text", "model", "key"}
        self.gemini_tts_requests: list[dict] = []
        self.gemini_tts_mode = "ok"  # ok | daily_limit | minute_limit | error500
        self.gemini_tts_minute_failures = 0  # in "minute_limit" mode that many requests are refused, then it reads
        # Google Cloud Text-to-Speech (/v1/text:synthesize): {"input", "voice", "audioConfig", "key"}
        self.google_tts_requests: list[dict] = []
        self.google_tts_mode = "ok"  # ok | billing | error500
        self.reels: dict[str, dict] = {}  # video_id -> {"uploaded", "bytes", "finishes", "state", "description", ...}
        # Instagram, through the Page's token: the account linked to FACEBOOK_PAGE (None: not linked), Reel containers
        # by id {caption, bytes, reads, state}, the account's media newest first {id, caption, permalink, timestamp}.
        self.instagram_account: dict | None = {"id": INSTAGRAM_USER, "username": INSTAGRAM_USERNAME}
        self.instagram_containers: dict[str, dict] = {}
        self.instagram_media: list[dict] = []
        self.instagram_busy_reads = 0  # that many status reads of a container say IN_PROGRESS before FINISHED
        self.instagram_container_error = False  # a container ends ERROR instead of FINISHED
        self.instagram_publish_replies_lost = 0  # that many publishes go through but answer 500
        self.instagram_refusal: int | None = None  # every Instagram call answers with this Graph error code
        # The token may read the Page's linked account but not the account itself (no instagram_basic): asking for its
        # username, nested or on its own, answers 403 code 10.
        self.instagram_username_refused = False
        # The Page field that holds the linked account: Meta fills `connected_instagram_account` for some links.
        self.instagram_link_field = "instagram_business_account"
        self.instagram_upload_refused = False  # the upload server answers its `debug_info` 400 (rupload's shape)
        self.instagram_upload_paths: list[str] = []  # the path each file was sent to
        self.instagram_calls: list[str] = []  # "container", "upload", "status", "publish", "permalink", "media"
        # The linked account's Instagram Insights: {metric: {"YYYY-MM-DD" (Vietnam day): value}} over the defaults, which
        # give a day its number from its date; `instagram_insights_refused` is a token without instagram_manage_insights
        # (code 10); a metric in `instagram_metrics_dropped` is refused as Meta refuses a retired one.
        self.instagram_insights: dict[str, dict[str, int]] = {}
        self.instagram_insights_refused = False
        # The followers' audience by breakdown ({"gender": {"F": 72, ...}}); an empty dict answers like an account under
        # 100 followers (code 100).
        self.instagram_audience: dict[str, dict[str, int]] = {
            "gender": {"F": 72, "M": 27, "U": 1},
            "age": {"18-24": 30, "25-34": 45, "35-44": 15, "45-54": 10},
            "city": {"Ho Chi Minh City, Vietnam": 38, "Hanoi, Vietnam": 24},
        }
        self.instagram_metrics_dropped: set[str] = set()
        self.instagram_followers: int | None = 1204
        self.instagram_insights_calls: list[str] = []
        # A Reel's Media Insights by media id (over the defaults below); a metric in `instagram_media_dropped` makes a call
        # that asks for it fail with (#100), as Meta does for a metric a media does not have; `instagram_media_gone`
        # Reels answer (#100) to every metric.
        self.instagram_media_insights: dict[str, dict[str, int]] = {}
        self.instagram_media_dropped: set[str] = set()
        self.instagram_media_gone: set[str] = set()
        # Photo and text posts on the Page's feed ("Bài viết"), by post id: {"message", "published", "scheduled",
        # "photo": bytes or None, "photos": the attached photos of a post of several}; their numbers by post id (reach,
        # shares, comments, reactions).
        self.page_posts: dict[str, dict] = {}
        self.page_photos: dict[str, dict] = {}  # unpublished photos waiting to be attached to a feed post
        self.page_post_calls = 0
        self.page_post_replies_lost = 0  # that many posts are made, then answer 500
        self.page_post_refusals = 0  # that many posts are refused: 400 and nothing is posted
        self.page_post_errors = 0  # that many posts fail on Facebook's side: 500 and nothing is posted
        self.page_scheduled_photo_without_post_id = False  # a scheduled photo answers with the photo's id only
        self.page_post_numbers: dict[str, dict] = {}
        self.page_post_reach_retired = False  # post_total_media_view_unique is refused, (#100) like a retired metric
        self.facebook_finish_fails = 0  # that many finish calls fail: 500 without publishing
        self.facebook_finish_refusals = 0  # that many finish calls are refused: 400 without publishing
        self.facebook_busy_reads = 0  # that many status reads say "processing" before the real status
        self.facebook_empty_status = False  # status reads answer 200 without a status
        self.facebook_finish_replies_lost = 0  # that many finish calls publish, then answer 500
        self.facebook_finish_draft = False  # a finished reel stays in draft, as while Facebook still processes it
        # What the user token manages; each Page's access_token is FACEBOOK_TOKEN.
        self.facebook_pages = [{"id": FACEBOOK_PAGE, "name": "Trang Dưỡng Sinh", "tasks": ["CREATE_CONTENT", "MANAGE"]}]
        self.facebook_processing = "ok"  # ok | error | rejected (the doc's shape: only the phase says so) | busy
        self.facebook_status_fails = 0  # that many status reads answer 400, as a rate limit may
        self.facebook_delete_refusals = 0  # that many deletes are refused: 403 and the reel stays
        self.facebook_cover_refusals = 0  # that many covers are refused: 400 and the reel keeps its own
        # A reel's numbers by video_id: views, shares, comments, reactions; a missing one is left out of the answer.
        self.facebook_insights: dict[str, dict] = {}
        self.facebook_insights_calls = 0
        self.facebook_insights_refused = False  # the token lacks read_insights: 403, code 200
        self.facebook_insights_gone: set[str] = set()  # reels Facebook no longer has
        # Video Insights metrics Meta has retired: a call asking for any of them fails whole, (#100) like Meta's.
        self.facebook_retired_metrics: set[str] = set()
        self.facebook_followers: int | None = 1200  # a Page's followers_count; None leaves it out of the answer
        # A Page's profile picture link (picture{url}); None leaves it out of the answer.
        self.facebook_picture: str | None = None
        self.facebook_page_info_refused = False  # the token cannot read the Page: 403, code 200
        # Comments by id: {"object": reel id, "message", "from": {"id", "name"}, "edits"}
        self.facebook_comments: dict[str, dict] = {}
        self.facebook_comment_refused = False  # the token lacks pages_manage_engagement: 403, code 200
        self.facebook_comment_replies_lost = 0  # that many comments are written, then answer 500
        # (status, code, message) answered to every new comment, which is not written; None: comments are taken.
        self.facebook_comment_error: tuple[int, int, str] | None = None
        self.facebook_comment_calls = 0  # new comments asked for, taken or not
        # Reels whose comments the token cannot read: 400, code 100, subcode 33, as Facebook answers for a reel it
        # will not show this token and for one it no longer has (a lost reel's comments answer the same).
        self.facebook_comments_unreadable: set[str] = set()
        # Page Insights by metric name: {end_time: value}; a metric in `facebook_page_metrics_dropped` is refused as
        # Meta refuses a retired one, and `facebook_page_insights_refused` refuses them all (no read_insights).
        self.facebook_page_insights: dict[str, dict[str, int]] = {
            "page_media_view": {"2026-11-02T08:00:00+0000": 900, "2026-11-03T08:00:00+0000": 1100},
            "page_total_media_view_unique": {"2026-11-02T08:00:00+0000": 600, "2026-11-03T08:00:00+0000": 700},
            "page_post_engagements": {"2026-11-02T08:00:00+0000": 40, "2026-11-03T08:00:00+0000": 55},
        }
        self.facebook_page_metrics_dropped: set[str] = set()
        # Google Sheets: the spreadsheets shared with the service account, and ids that were not shared.
        self.sheets: dict[str, dict[str, list[list]]] = {}
        self.sheets_unshared: set[str] = set()
        # Shopee Affiliate: the apps it knows (App ID -> Secret, checked in the signature), its answers and its calls.
        self.shopee_apps = {SHOPEE_APP_ID: SHOPEE_SECRET}
        self.shopee_mode = "ok"  # ok | rate_limit | error500
        self.shopee_offers: dict[str, list[dict]] = {}  # keyword -> nodes; a missing keyword gets default_offers
        self.shopee_items: dict[int, dict | None] = {}  # itemId -> node now; None: no longer offered
        self.shopee_conversions: list[dict] = []  # conversionReport nodes
        self.shopee_queries: list[str] = []
        self.shopee_links: list[dict] = []  # {"origin", "sub_ids", "link"}
        # s.shopee.vn/<code> -> where it redirects, as Shopee's affiliate redirect writes it; a missing code is a 404.
        self.shopee_short_links: dict[str, str] = {}
        self.facebook_page_insights_refused = False
        # TikTok (Login Kit + Content Posting API): the accounts it knows by open_id, which code logs in which one,
        # the tokens it gave (each refresh replaces the refresh token: the old one stops working), and its posts by
        # publish_id: {"mode", "post_info", "source_info", "bytes", "reads"}.
        self.tiktok_users: dict[str, dict] = {
            TIKTOK_OPEN_ID: {
                "open_id": TIKTOK_OPEN_ID,
                "union_id": "tt-union-an",
                "username": "anlanhsk",
                "display_name": "An Lành SK",
                "avatar_url": "https://p16.tiktokcdn.com/an.jpg",
            }
        }
        self.tiktok_codes: dict[str, str] = {TIKTOK_CODE: TIKTOK_OPEN_ID}
        self.tiktok_access: dict[str, str] = {}  # access token -> open_id
        self.tiktok_refresh: dict[str, str] = {}  # refresh token -> open_id
        self.tiktok_token_count = 0
        self.tiktok_expires_in = 86400
        self.tiktok_revoked: list[str] = []
        self.tiktok_privacy_options = ["PUBLIC_TO_EVERYONE", "MUTUAL_FOLLOW_FRIENDS", "SELF_ONLY"]
        self.tiktok_unaudited = False  # a direct post other than SELF_ONLY is refused, as before TikTok's audit
        self.tiktok_init_error: str | None = None  # an error code every init answers with (e.g. rate_limit_exceeded)
        self.tiktok_upload_fails = 0  # that many chunk uploads answer 500
        self.tiktok_busy_reads = 0  # that many status reads say PROCESSING_DOWNLOAD before the final status
        self.tiktok_post_fails = False  # the final status is FAILED
        self.tiktok_posts: dict[str, dict] = {}
        self.tiktok_calls: list[str] = []  # the path of every TikTok call, in order
        # The scopes a token is granted; add ",video.list" for the app once TikTok approved it.
        self.tiktok_scope = "user.info.basic,video.upload,video.publish"
        # video.query: numbers by video id (else 500 views); an id in `tiktok_videos_gone` is left out.
        self.tiktok_videos: dict[str, dict] = {}
        self.tiktok_videos_gone: set[str] = set()
        # oEmbed answers by the post's link ("Dán link bài đã đăng"): one set here, else a plain answer naming the
        # TikTok account in the link (YouTube: @anngon); a link in `oembed_gone` answers 404, as a removed post.
        self.oembed: dict[str, dict] = {}
        self.oembed_gone: set[str] = set()
        # YouTube Data API videos by id: numbers set here, else 321 views; an id in `youtube_gone` is left out of the
        # answer, as a deleted or private Short. `youtube_error` answers every call with that HTTP status.
        self.youtube_videos: dict[str, dict] = {}
        self.youtube_gone: set[str] = set()
        self.youtube_error: int | None = None
        self.youtube_calls: list[list[str]] = []
        # Google's OAuth and YouTube's resumable upload: the channel each code, access and refresh token is for.
        self.google_codes: dict[str, str] = {GOOGLE_CODE: YOUTUBE_CHANNEL_ID}
        self.google_access: dict[str, str] = {}
        self.google_refresh: dict[str, str] = {}
        self.google_token_count = 0
        self.google_expires_in = 3600
        self.google_revoked: list[str] = []
        self.youtube_channels: dict[str, dict] = {
            YOUTUBE_CHANNEL_ID: {"title": "Ăn Ngon Sống Khỏe", "customUrl": "@anngonsongkhoe"}
        }
        # Upload sessions by id: {channel, body, size, bytes, video}; `video` is the YouTube id once complete.
        self.youtube_uploads: dict[str, dict] = {}
        self.youtube_upload_error: str | None = None  # a reason every new session answers 403 with
        self.youtube_upload_cuts = 0  # that many file sends keep only half the bytes and answer 503
        self.youtube_upload_calls: list[str] = []  # "init", "send", "query", in order
        # Reels on a Page posted outside the app (Meta Business Suite), by Page id: what /video_reels lists,
        # {id, description, created_time (Graph's format), length, picture, published}.
        self.page_reels: dict[str, list[dict]] = {}
        self.page_reels_calls = 0
        self.page_reels_error = False  # every listing answers 500
        self.oembed_calls: list[str] = []
        self.server = ThreadingHTTPServer(("127.0.0.1", port), self._handler())
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def start(self) -> "FakeServices":
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def stop(self) -> None:
        self.claude_hang = False
        self.server.shutdown()
        self.server.server_close()

    def env(self) -> dict[str, str]:
        return {
            "ANTHROPIC_API_KEY": "fake-claude-key",
            "ANTHROPIC_BASE_URL": self.url,
            "PIXABAY_API_KEY": PIXABAY_KEY,
            "PIXABAY_API_URL": f"{self.url}/api/",
            "PEXELS_API_KEY": PEXELS_KEY,
            "PEXELS_API_URL": f"{self.url}/pexels",
            "OPENVERSE_API_URL": f"{self.url}/openverse",
            "WIKIMEDIA_API_URL": f"{self.url}/wikimedia/w/api.php",
            "UNSPLASH_API_URL": f"{self.url}/unsplash",
            "UNSPLASH_ACCESS_KEY": UNSPLASH_KEY,
            "OPENVERSE_CLIENT_ID": OPENVERSE_CLIENT_ID,
            "OPENVERSE_CLIENT_SECRET": OPENVERSE_CLIENT_SECRET,
            "ELEVENLABS_API_KEY": ELEVENLABS_KEY,
            "ELEVENLABS_API_URL": self.url,
            "VIENEU_API_URL": f"{self.url}/vieneu/api",
            "VIENEU_API_KEY": "",  # a key from a developer's .env must not offer VieNeu voices in every test
            "GOOGLE_TTS_API_URL": f"{self.url}/google-tts",
            "GOOGLE_TTS_API_KEY": "",  # the same for Google's voices
            "IMAGE_GEN_API_KEY": IMAGE_GEN_KEY,
            "IMAGE_GEN_API_URL": f"{self.url}/gemini",
            # IMAGE_GEN_PROVIDER is left unset: both providers are set up, so Cloudflare is the default
            # (image_providers.default); the Gemini tests set it themselves.
            "IMAGE_GEN_CF_API_URL": f"{self.url}/cloudflare/client/v4",
            "IMAGE_GEN_CF_ACCOUNT_ID": "test-account",
            "IMAGE_GEN_CF_API_KEY": IMAGE_GEN_CF_KEY,
            "FACEBOOK_API_URL": f"{self.url}/facebook",
            "INSTAGRAM_UPLOAD_URL": f"{self.url}/instagram-upload",
            "SHOPEE_AFFILIATE_API_URL": f"{self.url}/shopee/graphql",
            "SHOPEE_SHORT_LINK_URL": f"{self.url}/shopee-short",
            "TIKTOK_API_URL": f"{self.url}/tiktok",
            "TIKTOK_OEMBED_URL": f"{self.url}/oembed/tiktok",
            "YOUTUBE_API_URL": f"{self.url}/youtube/v3",
            "YOUTUBE_API_KEY": YOUTUBE_KEY,
            "YOUTUBE_OEMBED_URL": f"{self.url}/oembed/youtube",
            "TIKTOK_CLIENT_KEY": TIKTOK_CLIENT_KEY,
            "TIKTOK_CLIENT_SECRET": TIKTOK_CLIENT_SECRET,
            "GOOGLE_CLIENT_ID": GOOGLE_CLIENT_ID,
            "GOOGLE_CLIENT_SECRET": GOOGLE_CLIENT_SECRET,
            "GOOGLE_OAUTH_URL": f"{self.url}/google",
            "YOUTUBE_UPLOAD_URL": f"{self.url}/youtube-upload",
            "CHANGELOG_URL": f"{self.url}/changelog.json",
            "GOOGLE_SHEETS_API_URL": f"{self.url}/google-sheets",
            "GOOGLE_SERVICE_ACCOUNT_JSON": self._service_account_json(),
            "TELEGRAM_API_URL": f"{self.url}/telegram",
        }

    def _service_account_json(self) -> str:
        """A service account key file as Google gives it, whose `token_uri` is this fake."""
        pem = (
            _sheet_key()
            .private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
            .decode()
        )
        return json.dumps(
            {"client_email": SHEET_ROBOT, "private_key": pem, "token_uri": f"{self.url}/google-sheets/token"}
        )

    def _sheet_token(self, form: dict) -> tuple[int, dict]:
        """OAuth for service accounts: the signature and the claims of the JWT are checked."""
        try:
            header, claims, signature = form["assertion"].split(".")

            def decoded(part: str) -> bytes:
                return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))

            _sheet_key().public_key().verify(
                decoded(signature), f"{header}.{claims}".encode(), padding.PKCS1v15(), hashes.SHA256()
            )
            said = json.loads(decoded(claims))
            assert said["iss"] == SHEET_ROBOT and said["scope"].endswith("/spreadsheets.readonly")
        except (KeyError, ValueError, AssertionError, InvalidSignature):
            return 400, {"error": "invalid_grant"}
        return 200, {"access_token": SHEET_TOKEN, "expires_in": 3600}

    def _sheet_values(self, authorization: str | None, path: str, query: dict) -> tuple[int, dict]:
        """`values.get`: `sheets` maps a spreadsheet id to its tabs, a tab's rows holding for each cell the text shown,
        or (value held, text shown). A spreadsheet in `sheets_unshared` was never shared with the service account."""
        if authorization != f"Bearer {SHEET_TOKEN}":
            return 401, {"error": {"message": "unauthenticated"}}
        sheet, _, cells = path.removeprefix("/google-sheets/v4/spreadsheets/").partition("/values/")
        if sheet in self.sheets_unshared:
            return 403, {"error": {"status": "PERMISSION_DENIED"}}
        if sheet not in self.sheets:
            return 404, {"error": {"status": "NOT_FOUND"}}
        tab = urllib.parse.unquote(cells).strip("'").replace("''", "'")
        if tab not in self.sheets[sheet]:
            return 400, {"error": {"message": "Unable to parse range"}}
        held = query.get("valueRenderOption") == "UNFORMATTED_VALUE"
        values = [
            [(cell[0] if held else cell[1]) if isinstance(cell, tuple) else cell for cell in row]
            for row in self.sheets[sheet][tab]
        ]
        return 200, {"values": values}

    def telegram_sent(self, method: str | None = None) -> list[dict]:
        with self.lock:
            return [fields for name, fields in self.telegram_calls if method is None or name == method]

    def _telegram(self, path: str, content_type: str, raw: bytes) -> tuple[int, dict]:
        method = path.rsplit("/", 1)[1]
        if content_type.startswith("multipart/"):
            message = BytesParser(policy=email_policy.default).parsebytes(
                f"Content-Type: {content_type}\r\n\r\n".encode() + raw
            )
            fields = {}
            for part in message.iter_parts():
                name = part.get_param("name", header="content-disposition")
                data = part.get_payload(decode=True)
                if part.get_filename():
                    fields["_file"] = len(data)
                else:
                    text = data.decode()
                    fields[name] = json.loads(text) if name == "reply_markup" else text
        else:
            fields = json.loads(raw or b"{}")
        with self.lock:
            self.telegram_calls.append((method, fields))
        if method == "getMe":
            return 200, {"ok": True, "result": {"id": 4242, "is_bot": True, "username": "reels_test_bot"}}
        chat = fields.get("chat_id")
        if chat is not None and int(chat) in self.telegram_blocked:
            return 403, {"ok": False, "error_code": 403, "description": "Forbidden: bot was blocked by the user"}
        if method in ("sendMessage", "sendVideo"):
            return 200, {"ok": True, "result": {"message_id": len(self.telegram_calls)}}
        return 200, {"ok": True, "result": True}

    def image_url(self, name: str) -> str:
        return f"{self.url}/img/{name}.jpg"

    # --- request handling ---

    def _claude(self, body: dict) -> tuple[int, dict]:
        content = body["messages"][-1]["content"]
        images = 0
        if isinstance(content, list):
            # Images (Anthropic "image" blocks, OpenAI "image_url" parts) then the text.
            images = sum(1 for part in content if part.get("type") in ("image", "image_url"))
            content = "\n".join(part.get("text", "") for part in content if part.get("type") == "text")
        prompt = content
        with self.lock:
            self.claude_prompts.append(prompt)
            self.claude_image_counts.append(images)
            reply = self.claude_replies.pop(0) if self.claude_replies else None
        while self.claude_hang:
            time.sleep(0.2)
        plan = re.search(r"chỉ lập ngày (\d+) đến ngày (\d+), mỗi ngày đúng (\d+) ý tưởng", prompt)
        frames = re.search(r'"khung_hinh": đúng (\d+) chuỗi', prompt)
        article = re.search(r"về chủ đề: (.+)", prompt) if '"hook": "1 dòng mở đầu"' in prompt else None
        if reply is None and article:
            reply = article_json(article.group(1).strip().rstrip("."))
        elif reply is None and plan:
            reply = plan_json(*(int(number) for number in plan.groups()))
        elif reply is None and frames:
            reply = analysis_json(int(frames.group(1)))
        elif reply is None and "THÊM VÀO OBJECT JSON TRÊN" in prompt:
            topic = prompt.split("theo đúng khung đó:\n", 1)[-1].split("\n", 1)[0].strip() or "sức khỏe"
            reply = learned_json(topic, self.default_seconds, with_analysis='"phan_tich"' in prompt)
        elif reply is None and "<gop-y>" in prompt:
            reply = revise_json(prompt)
        elif reply is None and "phong cách chữ và phụ đề KHÁC HẲN" in prompt:
            reply = text_looks_json()
        elif reply is None and "KỊCH BẢN SĂN SALE BUILD PC" in prompt:
            reply = buildpc_json(prompt)
        elif reply is None and "<loi-doc>" in prompt:
            reply = split_json(prompt)
        elif reply is None:
            topic = prompt.split("Chủ đề: ", 1)[-1].split("\n", 1)[0].strip() or "sức khỏe"
            reply = script_json(topic, self.default_seconds)
            if "HIỆU ỨNG CHO TỪNG CẢNH" in prompt:
                # "AI gợi ý hiệu ứng": a transition on every scene, a sound on the first, a line of text on the second.
                for index, scene in enumerate(reply["scenes"]):
                    scene["effects"] = {"transition": ["circle", "zoom", "slide"][index % 3], "color": None}
                reply["scenes"][0]["effects"]["sounds"] = [{"sound": "ding", "start": 0.2}]
                reply["scenes"][1]["effects"]["layer"] = {"text": "Dễ *trồng*", "start": 0, "seconds": 1}
            if "KIỂU CHỮ CHO VIDEO NÀY" in prompt:
                # "AI chọn kiểu chữ cho từng video": a dark box, kept as typed, captions word by word.
                reply["text_look"] = {"text_style": "dark", "text_case": "keep", "captions": "word"}
        text = reply if isinstance(reply, str) else json.dumps(reply, ensure_ascii=False)
        return 200, {
            "id": "msg_fake",
            "type": "message",
            "role": "assistant",
            "model": body.get("model", "fake"),
            "content": [{"type": "text", "text": text}],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {"input_tokens": len(prompt) // 4, "output_tokens": len(text) // 4},
        }

    def _chat(self, authorization: str | None, body: dict) -> tuple[int, dict]:
        with self.lock:
            self.chat_requests.append({"model": body.get("model"), "authorization": authorization})
        if authorization != f"Bearer {OPENAI_KEY}":
            return 401, {"error": {"message": "Incorrect API key provided", "type": "invalid_request_error"}}
        status, message = self._claude(body)
        text = message["content"][0]["text"]
        return status, {
            "id": "chatcmpl-fake",
            "object": "chat.completion",
            "model": body.get("model", "fake"),
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": text},
                    "finish_reason": self.chat_finish_reason,
                }
            ],
            "usage": {"prompt_tokens": message["usage"]["input_tokens"], "completion_tokens": len(text) // 4},
        }

    def _voices(self, key: str | None) -> tuple[int, dict]:
        with self.lock:
            self.voice_list_requests += 1
        if not self.valid_key(key, ELEVENLABS_KEY):
            return 401, {"detail": {"status": "invalid_api_key", "message": "Invalid API key"}}
        return 200, {
            "voices": [
                {
                    "voice_id": "pNInz6obpgDQGcFmaJgB",
                    "name": "Adam",
                    "labels": {"gender": "male", "age": "middle aged", "accent": "american"},
                    "preview_url": f"{self.url}/voice-samples/adam.mp3",
                },
                {
                    "voice_id": "fake-voice-mai",
                    "name": "Mai",
                    "labels": {"gender": "female", "accent": "vietnamese"},
                    "preview_url": None,
                },
            ]
        }

    def _models(self, authorization: str | None, anthropic_key: str | None) -> tuple[int, dict]:
        if anthropic_key is not None:
            if anthropic_key != "fake-claude-key":
                return 401, {"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}
            ids = ["claude-haiku-5-5", "claude-sonnet-5-5"]
            data = [{"type": "model", "id": i, "display_name": i, "created_at": "2026-01-01T00:00:00Z"} for i in ids]
            return 200, {"data": data, "has_more": False, "first_id": ids[0], "last_id": ids[-1]}
        if authorization != f"Bearer {OPENAI_KEY}":
            return 401, {"error": {"message": "Incorrect API key provided"}}
        return 200, {"object": "list", "data": [{"id": i, "object": "model"} for i in OPENAI_MODELS]}

    def _clip_hits(self, source: str, keyword: str) -> list[str]:
        with self.lock:
            self.clip_queries.append((source, keyword))
        return [hashlib.sha1(f"{source}-{keyword}-{n}".encode()).hexdigest()[:8] for n in range(1, 4)]

    def _pexels_videos(self, query: dict, key: str | None) -> tuple[int, object]:
        if key != PEXELS_KEY:
            return 401, {"error": "Unauthorized"}
        videos = [
            {
                "id": int(name, 16),
                "image": self.image_url(f"clip-{name}"),
                "duration": 3,
                "video_files": [
                    {"file_type": "video/mp4", "width": 1080, "height": 1920, "link": f"{self.url}/clips/{name}.mp4"},
                    {"file_type": "video/mp4", "width": 360, "height": 640, "link": f"{self.url}/clips/{name}-sd.mp4"},
                ],
            }
            for name in self._clip_hits("pexels", query.get("query", ""))
        ]
        return 200, {"videos": videos, "total_results": len(videos)}

    def _pixabay_videos(self, query: dict) -> tuple[int, object]:
        if query.get("key") != PIXABAY_KEY:
            return 400, "[ERROR 400] Invalid or missing API key"
        hits = [
            {
                "id": int(name, 16),
                "duration": 3,
                "videos": {
                    "medium": {
                        "url": f"{self.url}/clips/{name}.mp4",
                        "width": 1280,
                        "height": 720,
                        "thumbnail": self.image_url(f"clip-{name}"),
                    },
                    "small": {"url": f"{self.url}/clips/{name}-sd.mp4", "width": 640, "height": 360, "thumbnail": ""},
                },
            }
            for name in self._clip_hits("pixabay", query.get("q", ""))
        ]
        return 200, {"total": len(hits), "totalHits": len(hits), "hits": hits}

    def _clip(self, name: str) -> bytes:
        """A 3 s vertical test clip, made once with FFmpeg."""
        with self.lock:
            self.clip_downloads.append(name)
            if self._clip_bytes is None:
                self._clip_bytes = subprocess.run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-f",
                        "lavfi",
                        "-i",
                        "testsrc=size=720x1280:rate=30:duration=3",
                        "-c:v",
                        "libx264",
                        "-pix_fmt",
                        "yuv420p",
                        "-movflags",
                        "+faststart+frag_keyframe+empty_moov",
                        "-f",
                        "mp4",
                        "-",
                    ],
                    capture_output=True,
                    check=True,
                ).stdout
            return self._clip_bytes

    def _pixabay(self, query: dict) -> tuple[int, object]:
        keyword = query.get("q", "")
        with self.lock:
            self.pixabay_queries.append(keyword)
            self.stock_searches.append(("pixabay", {k: v for k, v in query.items() if k != "key"}))
        if self.pixabay_mode == "cloudflare_block":
            # Cloudflare's bot check in front of Pixabay: an HTML page, whatever the key.
            return 429, b"<!DOCTYPE html><html><head><title>Just a moment...</title></head><body></body></html>"
        if self.pixabay_mode == "rate_limit":
            return 429, "API rate limit exceeded"
        if query.get("key") != PIXABAY_KEY:
            return 400, "[ERROR 400] Invalid or missing API key (https://pixabay.com/api/docs/)."
        if self.pixabay_mode == "error500":
            return 500, "server error"
        if self.pixabay_mode == "hang":
            time.sleep(30)
        if self.pixabay_mode == "empty":
            names = []
        else:
            names = self.pixabay_results.get(keyword) or [
                hashlib.sha1(f"{keyword}-{n}".encode()).hexdigest()[:10] for n in range(1, 4)
            ]
        hits = [
            {"id": n, "largeImageURL": self.image_url(name), "previewURL": self.image_url(name)}
            | (
                {"imageWidth": self.pixabay_sizes[name][0], "imageHeight": self.pixabay_sizes[name][1]}
                if name in self.pixabay_sizes
                else {}
            )
            for n, name in enumerate(names)
        ]
        return 200, {"total": len(hits), "totalHits": len(hits), "hits": hits}

    def _pexels(self, query: dict, key: str | None) -> tuple[int, object]:
        keyword = query.get("query", "")
        with self.lock:
            self.pexels_queries.append(keyword)
            self.stock_searches.append(("pexels", dict(query)))
        if key != PEXELS_KEY:
            return 401, {"error": "Invalid API key"}
        if self.pexels_mode == "error500":
            return 500, {"error": "server error"}
        names = self.pexels_results.get(keyword) or [
            hashlib.sha1(f"pexels-{keyword}-{n}".encode()).hexdigest()[:10] for n in range(1, 4)
        ]
        sizes = ("original", "large2x", "large", "medium", "small", "tiny")
        photos = [
            {
                "id": n,
                "width": 720,
                "height": 1280,
                "url": f"{self.url}/pexels-photo/{name}",
                "src": {size: self.image_url(name) for size in sizes},
            }
            for n, name in enumerate(names)
        ]
        return 200, {"total_results": len(photos), "page": 1, "per_page": len(photos), "photos": photos}

    def _openverse_token(self, form: dict) -> tuple[int, object]:
        with self.lock:
            self.openverse_token_requests += 1
        if (
            form.get("grant_type") != "client_credentials"
            or form.get("client_id") != OPENVERSE_CLIENT_ID
            or form.get("client_secret") != OPENVERSE_CLIENT_SECRET
        ):
            return 400, {"error": "invalid_client"}
        return 200, {"access_token": OPENVERSE_TOKEN, "token_type": "Bearer", "expires_in": 3600, "scope": "read"}

    def _openverse(self, query: dict, authorized: bool = False) -> tuple[int, object]:
        keyword = query.get("q", "")
        with self.lock:
            self.openverse_queries.append(keyword)
            self.openverse_authorized.append(authorized)
            self.stock_searches.append(("openverse", dict(query)))
        if self.openverse_mode == "error500":
            return 500, {"detail": "server error"}
        entries = self.openverse_results.get(keyword)
        if entries is None:
            entries = [
                {"name": hashlib.sha1(f"openverse-{keyword}-{n}".encode()).hexdigest()[:10], "license": "cc0"}
                for n in range(1, 4)
            ]
        results = [
            {
                "id": entry["name"],
                "title": entry["name"],
                "url": self.image_url(entry["name"]),
                "thumbnail": self.image_url(entry["name"]),
                "license": entry["license"],
                "foreign_landing_url": f"{self.url}/openverse/{entry['name']}",
                "width": 720,
                "height": 1280,
            }
            for entry in entries
        ]
        return 200, {"result_count": len(results), "page_count": 1, "page": 1, "results": results}

    def _wikimedia(self, query: dict, agent: str) -> tuple[int, object]:
        search = query.get("gsrsearch", "")
        with self.lock:
            self.wikimedia_queries.append(search)
            self.wikimedia_agents.append(agent)
            self.stock_searches.append(("wikimedia", dict(query)))
        if self.wikimedia_mode == "error500":
            return 500, {"error": "server error"}
        if self.wikimedia_mode == "rate_limit":
            return 429, {"error": {"code": "ratelimited"}}
        keyword = search.replace("filetype:bitmap", "").strip()
        entries = self.wikimedia_results.get(keyword)
        if entries is None:
            entries = [
                {"name": hashlib.sha1(f"wikimedia-{keyword}-{n}".encode()).hexdigest()[:10]} for n in range(1, 4)
            ]
        pages = []
        for index, entry in enumerate(entries, 1):
            name = entry["name"]
            license_name = entry.get("license", "Public domain")
            meta = {
                "LicenseShortName": {"value": license_name},
                "Artist": {
                    "value": entry.get(
                        "artist", f'<a href="https://commons.wikimedia.org/wiki/User:{name}">Tác giả {name}</a>'
                    )
                },
                "AttributionRequired": {"value": entry.get("attribution", "false")},
            }
            width, height = entry.get("width", 1280), entry.get("height", 1600)
            pages.append(
                {
                    "pageid": index,
                    "ns": 6,
                    "title": f"File:{name}.jpg",
                    "index": index,
                    "imageinfo": [
                        {
                            "url": self.image_url(name),
                            "descriptionurl": f"{self.url}/wikimedia/wiki/File:{name}.jpg",
                            "width": width,
                            "height": height,
                            "thumburl": self.image_url(name),
                            "thumbwidth": width,
                            "thumbheight": height,
                            "mime": entry.get("mime", "image/jpeg"),
                            "extmetadata": meta,
                        }
                    ],
                }
            )
        # Like the real API, pages come in no particular order: `index` gives the search's.
        return 200, {"batchcomplete": True, "query": {"pages": list(reversed(pages))}}

    def _unsplash(self, query: dict, authorization: str | None) -> tuple[int, object]:
        keyword = query.get("query", "")
        with self.lock:
            self.unsplash_queries.append(keyword)
            self.stock_searches.append(("unsplash", dict(query)))
        if authorization != f"Client-ID {UNSPLASH_KEY}":
            return 401, {"errors": ["OAuth error: The access token is invalid"]}
        if self.unsplash_mode == "rate_limit":
            return 403, "Rate Limit Exceeded"
        if self.unsplash_mode == "error500":
            return 500, {"errors": ["server error"]}
        names = self.unsplash_results.get(keyword) or [
            hashlib.sha1(f"unsplash-{keyword}-{n}".encode()).hexdigest()[:10] for n in range(1, 4)
        ]
        results = [
            {
                "id": name,
                "width": 3000,
                "height": 4500,
                "urls": {size: self.image_url(name) for size in ("raw", "full", "regular", "small", "thumb")},
                "links": {"download_location": f"{self.url}/unsplash/photos/{name}/download"},
                "user": {"name": f"Photographer {name}"},
            }
            for name in names
        ]
        return 200, {"total": len(results), "total_pages": 1, "results": results}

    def _unsplash_download(self, name: str, authorization: str | None) -> tuple[int, object]:
        if authorization != f"Client-ID {UNSPLASH_KEY}":
            return 401, {"errors": ["OAuth error: The access token is invalid"]}
        with self.lock:
            self.unsplash_downloads.append(name)
        return 200, {"url": self.image_url(name)}

    @staticmethod
    def valid_key(key: str | None, known: str) -> bool:
        """The service's fake key, or another key of the same account a test made from it ("<known>-backup")."""
        return bool(key) and (key == known or key.startswith(f"{known}-"))

    def _tts(self, voice_id: str, key: str, body: dict) -> tuple[int, object]:
        with self.lock:
            self.tts_requests.append(
                {
                    "voice_id": voice_id,
                    "text": body.get("text"),
                    "model_id": body.get("model_id"),
                    "language_code": body.get("language_code"),
                }
                # Only a request that set a speed records one.
                | ({"speed": body["voice_settings"]["speed"]} if body.get("voice_settings") else {})
                # Only a test's own extra key records which key read.
                | ({"key": key} if key != ELEVENLABS_KEY else {})
            )
        if not self.valid_key(key, ELEVENLABS_KEY):
            return 401, {"detail": {"status": "invalid_api_key", "message": "Invalid API key"}}
        if (
            key in self.exhausted_keys
            or self.tts_mode == "quota"
            or (self.tts_ok_count is not None and len(self.tts_requests) > self.tts_ok_count)
        ):
            return 401, {"detail": {"status": "quota_exceeded", "message": "This request exceeds your quota"}}
        if self.tts_mode == "error500":
            return 500, {"detail": "server error"}
        return 200, self._tone(str(body.get("text", "")))

    @staticmethod
    def _tts_timed(text: str, audio: bytes) -> dict:
        """The answer of `with-timestamps`: the tone and each character's seconds, 0.3 s per word as in _tone (the
        characters of a word share its 0.3 s evenly; a space ends where the next word begins)."""
        starts, ends, at = [0.0] * len(text), [0.0] * len(text), 0.0
        for match in re.finditer(r"\S+", text):
            step = 0.3 / len(match.group())
            for offset, index in enumerate(range(match.start(), match.end())):
                starts[index], ends[index] = round(at + offset * step, 3), round(at + (offset + 1) * step, 3)
            at += 0.3
        return {
            "audio_base64": base64.b64encode(audio).decode(),
            "alignment": {
                "characters": list(text),
                "character_start_times_seconds": starts,
                "character_end_times_seconds": ends,
            },
        }

    VIENEU_VOICES = [
        {"id": "Ngọc Lan", "name": "Ngọc Lan", "description": "Nữ · Bắc · Truyền cảm", "engine": "v4"},
        {"id": "Đăng Quân", "name": "Đăng Quân", "description": "Nam · Nam · Review", "engine": "v4"},
        {"id": "Trí Phương", "name": "Trí Phương", "description": "Nam · Bắc · Review", "engine": "v4"},
    ]

    def _vieneu_voices(self, query: dict) -> tuple[int, dict]:
        # Public on the real service: the key is not checked, the engine filter is.
        voices = [voice for voice in self.VIENEU_VOICES if voice["engine"] == query.get("engine", "v4")]
        return 200, {"voices": [voice | {"gender": "female", "region": "north", "kind": "catalog"} for voice in voices]}

    def _vieneu_speech(self, authorization: str | None, body: dict) -> tuple[int, object]:
        with self.lock:
            self.vieneu_requests.append(
                {name: body.get(name) for name in ("voice", "input", "model", "response_format")}
                | {"authorization": authorization}
            )

        def failed(status: int, message: str, code: str | None = None) -> tuple[int, dict]:
            return status, {"error": {"message": message, "type": "error", "param": None, "code": code}}

        key = (authorization or "").removeprefix("Bearer ")
        if not self.valid_key(key, VIENEU_KEY):
            return failed(401, "Invalid or revoked API key.")
        if self.vieneu_mode == "trial_limit" or key in self.exhausted_keys:
            return failed(429, "Trial daily limit reached.", "TRIAL_API_DAILY_LIMIT")
        if self.vieneu_mode == "error500":
            return failed(500, "server error")
        if body.get("voice") not in {voice["id"] for voice in self.VIENEU_VOICES}:
            return failed(400, "Unknown voice for engine v4.")
        return 200, self._tone(str(body.get("input", "")))

    GEMINI_TTS_VOICES = {"Kore", "Puck", "Charon"}

    @staticmethod
    def _gemini_failed(status: int, message: str, state: str, metric: str = "") -> tuple[int, dict]:
        details = [{"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{"quotaId": metric}]}]
        return status, {"error": {"code": status, "message": message, "status": state, "details": details}}

    def _gemini_speech(self, key: str | None, body: dict) -> tuple[int, dict]:
        try:
            text = body["input"][0]["content"][0]["text"]
            voice = body["generation_config"]["speech_config"][0]["voice"]
        except (KeyError, IndexError, TypeError):
            return self._gemini_failed(400, "Invalid request.", "INVALID_ARGUMENT")
        with self.lock:
            self.gemini_tts_requests.append({"voice": voice, "text": text, "model": body.get("model"), "key": key})
            refused_minute = self.gemini_tts_mode == "minute_limit" and self.gemini_tts_minute_failures > 0
            if refused_minute:
                self.gemini_tts_minute_failures -= 1
        if not self.valid_key(key, IMAGE_GEN_KEY):
            return self._gemini_failed(400, "API key not valid. Please pass a valid API key.", "INVALID_ARGUMENT")
        if self.gemini_tts_mode == "daily_limit" or key in self.exhausted_keys:
            return self._gemini_failed(
                429,
                "You exceeded your current quota.",
                "RESOURCE_EXHAUSTED",
                "GenerateRequestsPerDayPerProjectPerModel-FreeTier",
            )
        if refused_minute:
            return self._gemini_failed(
                429,
                "You exceeded your current quota.",
                "RESOURCE_EXHAUSTED",
                "GenerateRequestsPerMinutePerProjectPerModel-FreeTier",
            )
        if self.gemini_tts_mode == "error500":
            return self._gemini_failed(500, "Internal error encountered.", "INTERNAL")
        if voice not in self.GEMINI_TTS_VOICES:
            return self._gemini_failed(400, f"Unknown voice {voice}.", "INVALID_ARGUMENT")
        audio = base64.b64encode(self._wav_tone(str(text))).decode()
        return 200, {"steps": [{"type": "model_output", "content": [{"type": "audio", "data": audio}]}]}

    @staticmethod
    def _wav_tone(text: str) -> bytes:
        # The same tone as _tone, as the 24 kHz mono 16-bit WAV Gemini answers with.
        rate, seconds = 24000, 0.3 * max(1, len(text.split()))
        frames = b"".join(
            struct.pack("<h", int(8000 * math.sin(2 * math.pi * 330 * index / rate)))
            for index in range(int(rate * seconds))
        )
        out = io.BytesIO()
        with wave.open(out, "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(rate)
            file.writeframes(frames)
        return out.getvalue()

    GOOGLE_VOICES = [
        {"languageCodes": ["vi-VN"], "name": "vi-VN-Chirp3-HD-Achernar", "ssmlGender": "FEMALE"},
        {"languageCodes": ["vi-VN"], "name": "vi-VN-Neural2-D", "ssmlGender": "MALE"},
        {"languageCodes": ["vi-VN"], "name": "vi-VN-Standard-A", "ssmlGender": "FEMALE"},
    ]

    @staticmethod
    def _google_tts_failed(status: int, message: str, reason: str) -> tuple[int, dict]:
        state = {400: "INVALID_ARGUMENT", 403: "PERMISSION_DENIED", 500: "INTERNAL"}.get(status, "UNKNOWN")
        details = [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": reason}] if reason else []
        return status, {"error": {"code": status, "message": message, "status": state, "details": details}}

    def _google_voices(self, key: str | None, query: dict) -> tuple[int, dict]:
        if key != GOOGLE_TTS_KEY:
            return self._google_tts_failed(400, "API key not valid. Please pass a valid API key.", "API_KEY_INVALID")
        language = query.get("languageCode")
        voices = [voice for voice in self.GOOGLE_VOICES if not language or language in voice["languageCodes"]]
        return 200, {"voices": [voice | {"naturalSampleRateHertz": 24000} for voice in voices]}

    def _google_speech(self, key: str | None, body: dict) -> tuple[int, dict]:
        with self.lock:
            self.google_tts_requests.append(
                {name: body.get(name) for name in ("input", "voice", "audioConfig")} | {"key": key}
            )
        if key != GOOGLE_TTS_KEY:
            return self._google_tts_failed(400, "API key not valid. Please pass a valid API key.", "API_KEY_INVALID")
        if self.google_tts_mode == "billing":
            return self._google_tts_failed(403, "This API method requires billing to be enabled.", "BILLING_DISABLED")
        if self.google_tts_mode == "error500":
            return self._google_tts_failed(500, "Internal error encountered.", "")
        voice = (body.get("voice") or {}).get("name")
        if voice not in {item["name"] for item in self.GOOGLE_VOICES}:
            return self._google_tts_failed(400, f"Voice '{voice}' does not exist.", "")
        audio = self._tone(str((body.get("input") or {}).get("text", "")))
        return 200, {"audioContent": base64.b64encode(audio).decode()}

    @staticmethod
    def _tone(text: str) -> bytes:
        # A tone instead of speech, 0.3 s per word, so tests can tell how long each narration is.
        seconds = 0.3 * max(1, len(text.split()))
        return subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                f"sine=frequency=330:duration={seconds}",
                "-ac",
                "1",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "64k",
                "-f",
                "mp3",
                "-",
            ],
            capture_output=True,
            check=True,
        ).stdout

    def _image_gen(self, key: str | None, body: dict) -> tuple[int, dict]:
        try:
            parts = list(body["contents"][0]["parts"])
        except (KeyError, IndexError, TypeError):
            parts = []
        prompt = next((str(part["text"]) for part in parts if isinstance(part, dict) and "text" in part), "")
        sent = next((part["inlineData"] for part in parts if isinstance(part, dict) and "inlineData" in part), None)
        with self.lock:
            self.image_gen_prompts.append(prompt)
            calls = len(self.image_gen_prompts)
            if sent is not None:
                with Image.open(io.BytesIO(base64.b64decode(sent["data"]))) as photo:
                    self.image_edit_requests.append({"prompt": prompt, "size": photo.size})
        if key != IMAGE_GEN_KEY:
            return 401, {
                "error": {"message": "API key not valid. Please pass a valid API key.", "status": "UNAUTHENTICATED"}
            }
        if self.image_gen_mode == "error500":
            return 500, {"error": {"message": "Internal error", "status": "INTERNAL"}}
        if self.image_gen_mode == "quota" or (self.image_gen_ok_count is not None and calls > self.image_gen_ok_count):
            return 429, {
                "error": {
                    "message": "Quota exceeded for quota metric 'GenerateRequests'",
                    "status": "RESOURCE_EXHAUSTED",
                }
            }
        if any(marker in prompt for marker in self.image_gen_refused):
            # Gemini answers a safety refusal with 200 and no candidates, not with an error.
            return 200, {"promptFeedback": {"blockReason": "SAFETY"}}
        digest = hashlib.sha1(prompt.encode()).digest()
        buffer = io.BytesIO()
        Image.new("RGB", (720, 1280), (digest[0], digest[1], digest[2])).save(buffer, "PNG")
        data = base64.b64encode(buffer.getvalue()).decode()
        return 200, {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/png", "data": data}}]}}]}

    def _cf_inpaint(self, authorization: str | None, body: dict) -> tuple[int, dict | bytes]:
        with (
            Image.open(io.BytesIO(bytes(body.get("image") or []))) as image,
            Image.open(io.BytesIO(bytes(body.get("mask") or []))) as mask,
        ):
            sizes = {"image": image.size, "mask": mask.size}
        with self.lock:
            self.cf_inpaint_requests.append({"prompt": str(body.get("prompt") or ""), **sizes})
        if authorization != f"Bearer {IMAGE_GEN_CF_KEY}":
            return 401, {
                "result": None,
                "success": False,
                "errors": [{"code": 10000, "message": "Authentication error"}],
            }
        if self.cf_inpaint_mode == "error500":
            return 500, {
                "result": None,
                "success": False,
                "errors": [{"code": 7000, "message": "Internal server error"}],
            }
        if self.cf_inpaint_mode == "quota":
            message = "you have used up your daily free allocation of 10,000 neurons"
            return 429, {"result": None, "success": False, "errors": [{"code": 4006, "message": message}]}
        buffer = io.BytesIO()
        Image.new("RGB", (body.get("width") or 512, body.get("height") or 512), CF_INPAINT_COLOR).save(buffer, "PNG")
        return 200, buffer.getvalue()

    def _subscription(self, key: str | None) -> tuple[int, dict]:
        with self.lock:
            self.usage_requests.append("elevenlabs")
        if key != ELEVENLABS_KEY:
            return 401, {"detail": {"status": "invalid_api_key", "message": "Invalid API key"}}
        if self.elevenlabs_usage_mode == "no_permission":
            return 401, {
                "detail": {
                    "status": "missing_permissions",
                    "message": "The API key you used is missing the permission user_read to execute this operation.",
                }
            }
        return 200, {**self.elevenlabs_usage, "status": "active", "next_character_count_reset_unix": 1795000000}

    def _cf_graphql(self, authorization: str | None, body: dict) -> tuple[int, dict]:
        variables = body.get("variables") or {}
        with self.lock:
            self.usage_requests.append(f"cloudflare:{variables.get('date')}")
        if authorization != f"Bearer {IMAGE_GEN_CF_KEY}":
            return 401, {"data": None, "errors": [{"message": "Authentication error"}]}
        # Like Cloudflare: a token without Account Analytics › Read is answered 200 with an error.
        if self.cf_analytics_mode == "no_permission" or "aiInferenceAdaptiveGroups" not in str(body.get("query")):
            return 200, {"data": None, "errors": [{"message": "not authorized for that account"}]}
        groups = [{"sum": {"totalNeurons": self.cf_neurons_today}}]
        return 200, {"data": {"viewer": {"accounts": [{"aiInferenceAdaptiveGroups": groups}]}}, "errors": None}

    def _cf_image_gen(self, authorization: str | None, body: dict) -> tuple[int, dict]:
        prompt = str(body.get("prompt") or "")
        with self.lock:
            self.cf_image_gen_prompts.append(prompt)
            calls = len(self.cf_image_gen_prompts)

        def failed(status: int, code: int, message: str) -> tuple[int, dict]:
            return status, {
                "result": None,
                "success": False,
                "errors": [{"code": code, "message": message}],
                "messages": [],
            }

        if authorization != f"Bearer {IMAGE_GEN_CF_KEY}":
            return failed(401, 10000, "Authentication error")
        if self.cf_image_gen_mode == "error500":
            return failed(500, 7000, "Internal server error")
        if self.cf_image_gen_mode == "quota" or (
            self.cf_image_gen_ok_count is not None and calls > self.cf_image_gen_ok_count
        ):
            return failed(429, 4006, "you have used up your daily free allocation of 10,000 neurons")
        if any(marker in prompt for marker in self.cf_image_gen_refused):
            return failed(200, 3030, "content policy violation: the prompt was flagged")
        # FLUX.1 schnell on Cloudflare ignores width/height and always answers a 1024x1024 JPEG.
        digest = hashlib.sha1(prompt.encode()).digest()
        buffer = io.BytesIO()
        Image.new("RGB", (1024, 1024), (digest[0], digest[1], digest[2])).save(buffer, "JPEG", quality=90)
        image = base64.b64encode(buffer.getvalue()).decode()
        return 200, {"result": {"image": image}, "success": True, "errors": [], "messages": []}

    def _reels_call(self, page: str, form: dict) -> tuple[int, dict]:
        if form.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        if page != FACEBOOK_PAGE:
            return 400, {"error": {"message": "Unknown page", "code": 100}}
        with self.lock:
            if form.get("upload_phase") == "start":
                video_id = str(len(self.reels) + 1000)
                self.reels[video_id] = {"uploaded": False, "bytes": 0, "finishes": 0, "state": "draft"}
                return 200, {"video_id": video_id, "upload_url": f"{self.url}/facebook-upload/{video_id}"}
            reel = self.reels[form["video_id"]]
            reel["finishes"] += 1
            if self.facebook_finish_refusals:
                self.facebook_finish_refusals -= 1
                return 400, {"error": {"message": "Invalid parameter", "code": 100}}
            if self.facebook_finish_fails:
                self.facebook_finish_fails -= 1
                return 500, {"error": {"message": "Service unavailable", "code": 2}}
            reel["description"] = form.get("description")
            reel["video_state"] = form.get("video_state")
            reel["scheduled_publish_time"] = form.get("scheduled_publish_time")
            if not self.facebook_finish_draft:
                reel["state"] = "scheduled" if form.get("video_state") == "SCHEDULED" else "published"
            if self.facebook_finish_replies_lost:
                self.facebook_finish_replies_lost -= 1
                return 500, {"error": {"message": "Service unavailable", "code": 2}}
        return 200, {"success": True}

    def _page_post(self, page: str, edge: str, form: dict, photo: bytes | None) -> tuple[int, dict]:
        """POST /{page-id}/feed (text) or /{page-id}/photos (multipart, the photo as `source`)."""
        if form.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        if page != FACEBOOK_PAGE:
            return 400, {"error": {"message": "Unknown page", "code": 100}}
        scheduled = form.get("scheduled_publish_time")
        if edge == "photos" and form.get("published") == "false" and not scheduled:
            # A photo uploaded unpublished, to be attached to a feed post of several photos: not a post itself.
            with self.lock:
                photo_id = f"photo_{len(self.page_photos) + 1}"
                self.page_photos[photo_id] = {"photo": photo, "temporary": form.get("temporary") == "true"}
            return 200, {"id": photo_id}
        attached = [
            json.loads(form[name])["media_fbid"]
            for name in sorted(
                (name for name in form if name.startswith("attached_media[")),
                key=lambda name: int(name.removeprefix("attached_media[").removesuffix("]")),
            )
        ]
        with self.lock:
            self.page_post_calls += 1
            if self.page_post_refusals:
                self.page_post_refusals -= 1
                return 400, {"error": {"message": "Invalid parameter", "code": 100}}
            if self.page_post_errors:
                self.page_post_errors -= 1
                return 500, {"error": {"message": "An unknown error has occurred.", "code": 1}}
            post_id = f"{FACEBOOK_PAGE}_{9000 + len(self.page_posts)}"
            self.page_posts[post_id] = {
                "message": form.get("message", ""),
                "published": form.get("published", "true") != "false",
                "scheduled": int(scheduled) if scheduled else None,
                "photo": photo,
                "photos": [
                    self.page_photos[photo_id]["photo"] for photo_id in attached if photo_id in self.page_photos
                ],
                "edge": edge,
            }
            if self.page_post_replies_lost:
                self.page_post_replies_lost -= 1
                return 500, {"error": {"message": "Service unavailable", "code": 2}}
        if edge == "photos":
            if scheduled and self.page_scheduled_photo_without_post_id:
                return 200, {"id": f"photo_{post_id}"}
            return 200, {"id": f"photo_{post_id}", "post_id": post_id}
        return 200, {"id": post_id}

    def _page_feed(self, edge: str, query: dict) -> tuple[int, dict]:
        """GET /{page-id}/feed (published posts) or /{page-id}/scheduled_posts, newest first."""
        if query.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        want = edge == "feed"
        with self.lock:
            data = [
                {"id": post_id, "message": post["message"]}
                for post_id, post in reversed(self.page_posts.items())
                if post["published"] == want
            ]
        return 200, {"data": data}

    def _page_post_read(self, post_id: str, query: dict) -> tuple[int, dict]:
        """GET /{post-id}: its status, or its shares, reactions and comments counts."""
        if query.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        post = self.page_posts[post_id]
        if "is_published" in query.get("fields", ""):
            reply = {"id": post_id, "is_published": post["published"]}
            if post["scheduled"]:
                reply["scheduled_publish_time"] = post["scheduled"]
            return 200, reply
        numbers = self.page_post_numbers.get(post_id, DEFAULT_ARTICLE_NUMBERS)
        reply = {
            "id": post_id,
            "reactions": {"data": [], "summary": {"total_count": numbers["reactions"]}},
            "comments": {"data": [], "summary": {"total_count": numbers["comments"]}},
        }
        if numbers["shares"]:
            reply["shares"] = {"count": numbers["shares"]}
        return 200, reply

    def _page_post_insights(self, post_id: str, query: dict) -> tuple[int, dict]:
        if query.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        if self.page_post_reach_retired or query.get("metric") != "post_total_media_view_unique":
            return 400, {"error": {"message": "(#100) The value must be a valid insights metric", "code": 100}}
        reach = self.page_post_numbers.get(post_id, DEFAULT_ARTICLE_NUMBERS)["reach"]
        metric = {"name": "post_total_media_view_unique", "period": "lifetime", "values": [{"value": reach}]}
        return 200, {"data": [metric]}

    def _speech_to_text(self, key: str | None, content_type: str, raw: bytes) -> tuple[int, dict]:
        message = BytesParser(policy=email_policy.default).parsebytes(
            f"Content-Type: {content_type}\r\n\r\n".encode() + raw
        )
        fields = {part.get_param("name", header="content-disposition"): part for part in message.iter_parts()}
        with self.lock:
            self.stt_requests.append(
                {
                    "model_id": fields["model_id"].get_content() if "model_id" in fields else None,
                    "bytes": len(fields["file"].get_payload(decode=True) or b"") if "file" in fields else 0,
                }
            )
        if key != ELEVENLABS_KEY:
            return 401, {"detail": {"status": "invalid_api_key", "message": "Invalid API key"}}
        if self.stt_mode == "quota":
            return 401, {"detail": {"status": "quota_exceeded", "message": "This request exceeds your quota"}}
        if self.stt_mode == "no_permission":
            return 401, {
                "detail": {
                    "type": "authentication_error",
                    "code": "unauthorized",
                    "message": "The API key you used is missing the permission speech_to_text to execute this "
                    "operation.",
                    "status": "missing_permissions",
                }
            }
        text = " ".join(word["text"] for word in self.stt_words)
        return 200, {"language_code": "vie", "language_probability": 0.97, "text": text, "words": self.stt_words}

    def _reel_cover(self, video_id: str, content_type: str, raw: bytes) -> tuple[int, dict]:
        """Video Thumbnails: a multipart form with the image as `source`."""
        message = BytesParser(policy=email_policy.default).parsebytes(
            f"Content-Type: {content_type}\r\n\r\n".encode() + raw
        )
        fields = {part.get_param("name", header="content-disposition"): part for part in message.iter_parts()}
        token = fields["access_token"].get_content() if "access_token" in fields else None
        if token != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        with self.lock:
            reel = self.reels.get(video_id)
            if reel is None:
                return 404, {"error": {"message": "Unknown video", "code": 100}}
            if self.facebook_cover_refusals:
                self.facebook_cover_refusals -= 1
                return 400, {"error": {"message": "Invalid parameter", "code": 100}}
            reel["cover"] = fields["source"].get_payload(decode=True)
            reel["cover_preferred"] = fields["is_preferred"].get_content()
        return 200, {"success": True}

    def _me(self, path: str, query: dict) -> tuple[int, dict]:
        token = query.get("access_token")
        if token not in (FACEBOOK_TOKEN, FACEBOOK_USER_TOKEN):
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        if path == "me":
            return 200, {"id": FACEBOOK_PAGE, "name": "Trang Dưỡng Sinh"} if token == FACEBOOK_TOKEN else {
                "id": "999",
                "name": "Người dùng hệ thống",
            }
        if token == FACEBOOK_TOKEN:
            return 400, {"error": {"message": "(#100) Tried accessing nonexisting field (accounts)", "code": 100}}
        return 200, {"data": [page | {"access_token": FACEBOOK_TOKEN} for page in self.facebook_pages]}

    def _page_info(self, page_id: str, query: dict) -> tuple[int, dict]:
        """GET /{page-id}?fields=name,followers_count,picture with the Page's own token, or
        ?fields=instagram_business_account{id,username}."""
        if query.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        fields = query.get("fields", "")
        if "instagram_business_account" in fields or "connected_instagram_account" in fields:
            if self.instagram_refusal is not None:
                return self._instagram_refused()
            if self.instagram_username_refused and "username" in fields:
                return 403, {"error": {"message": "(#10) Requires instagram_basic", "code": 10}}
            linked = self.instagram_account if page_id == FACEBOOK_PAGE else None
            reply = {"id": page_id}
            if linked and self.instagram_link_field in fields:
                asked = fields.split(self.instagram_link_field, 1)[1]
                nested = asked.startswith("{")
                reply[self.instagram_link_field] = dict(linked) if nested else {"id": linked["id"]}
            return 200, reply
        if self.facebook_page_info_refused:
            return 403, {"error": {"message": "(#200) Requires pages_read_engagement permission", "code": 200}}
        page = next(page for page in self.facebook_pages if page["id"] == page_id)
        reply = {"id": page_id, "name": page["name"]}
        if self.facebook_followers is not None:
            reply["followers_count"] = self.facebook_followers
        if self.facebook_picture is not None:
            reply["picture"] = {"data": {"url": self.facebook_picture, "is_silhouette": False}}
        return 200, reply

    def _instagram_insights(self, query: dict) -> tuple[int, dict]:
        """GET /{ig-user-id}/insights: `metric_type=total_value` for the window since..until (a day's total), or
        `follower_count` per day (`values`), in the shape Meta documents."""
        metric = query.get("metric", "")
        self.instagram_insights_calls.append(metric)
        if self.instagram_insights_refused:
            return 403, {"error": {"message": "(#10) Requires instagram_manage_insights permission", "code": 10}}
        if metric == "follower_demographics":
            counts = self.instagram_audience.get(query.get("breakdown", ""))
            if not counts:
                return 400, {"error": {"message": "(#100) Not enough followers for demographics", "code": 100}}
            results = [{"dimension_values": [key], "value": value} for key, value in counts.items()]
            return 200, {
                "data": [
                    {
                        "name": metric,
                        "period": "lifetime",
                        "total_value": {"breakdowns": [{"dimension_keys": [query["breakdown"]], "results": results}]},
                        "id": f"{INSTAGRAM_USER}/insights/{metric}/lifetime",
                    }
                ]
            }
        if metric in self.instagram_metrics_dropped or metric not in (
            "views",
            "reach",
            "total_interactions",
            "follower_count",
        ):
            return 400, {"error": {"message": "(#100) The value must be a valid insights metric", "code": 100}}
        zone = timezone(timedelta(hours=7))
        since = datetime.fromtimestamp(int(query.get("since", "0")), zone)
        until = datetime.fromtimestamp(int(query.get("until", "0")), zone)

        def number(day: date) -> int:
            base = {"views": 1000, "reach": 700, "total_interactions": 50, "follower_count": 0}[metric]
            default = base + day.day if metric != "follower_count" else day.day % 5
            return self.instagram_insights.get(metric, {}).get(day.isoformat(), default)

        if query.get("metric_type") == "total_value":
            return 200, {
                "data": [
                    {
                        "name": metric,
                        "period": "day",
                        "total_value": {"value": number(since.date())},
                        "id": f"{INSTAGRAM_USER}/insights/{metric}/day",
                    }
                ]
            }
        values, day = [], since.date()
        while datetime(day.year, day.month, day.day, tzinfo=zone) < until:
            end = datetime(day.year, day.month, day.day, tzinfo=zone) + timedelta(days=1)
            values.append({"value": number(day), "end_time": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S+0000")})
            day += timedelta(days=1)
        return 200, {
            "data": [
                {"name": metric, "period": "day", "values": values, "id": f"{INSTAGRAM_USER}/insights/{metric}/day"}
            ]
        }

    def _instagram_media_insights(self, media_id: str, query: dict) -> tuple[int, dict]:
        """GET /{media-id}/insights?metric=a,b,c: each metric's lifetime value in `values`, as Meta documents."""
        asked = [name for name in query.get("metric", "").split(",") if name]
        self.instagram_insights_calls.append(f"media:{media_id}:{','.join(asked)}")
        if self.instagram_insights_refused:
            return 403, {"error": {"message": "(#10) Requires instagram_manage_insights permission", "code": 10}}
        known = (
            "views",
            "reach",
            "likes",
            "comments",
            "shares",
            "saved",
            "total_interactions",
            "ig_reels_avg_watch_time",
        )
        if media_id in self.instagram_media_gone or any(
            name not in known or name in self.instagram_media_dropped for name in asked
        ):
            return 400, {"error": {"message": "(#100) The value must be a valid insights metric", "code": 100}}
        defaults = {
            "views": 1000,
            "reach": 800,
            "likes": 60,
            "comments": 5,
            "shares": 9,
            "saved": 12,
            "total_interactions": 86,
            "ig_reels_avg_watch_time": 6200,
        }
        numbers = defaults | self.instagram_media_insights.get(media_id, {})
        return 200, {
            "data": [
                {
                    "name": name,
                    "period": "lifetime",
                    "values": [{"value": numbers[name]}],
                    "id": f"{media_id}/insights/{name}/lifetime",
                }
                for name in asked
            ]
        }

    def _instagram_refused(self) -> tuple[int, dict]:
        code = self.instagram_refusal
        return 403, {"error": {"message": f"(#{code}) Instagram refused", "code": code}}

    def is_instagram(self, object_id: str) -> bool:
        return (
            object_id == INSTAGRAM_USER
            or object_id in self.instagram_containers
            or any(item["id"] == object_id for item in self.instagram_media)
        )

    def _instagram_post(self, path: str, form: dict) -> tuple[int, dict]:
        """POST /{ig-user-id}/media (a Reel container) or /{ig-user-id}/media_publish."""
        if form.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        if self.instagram_refusal is not None:
            return self._instagram_refused()
        with self.lock:
            if path.endswith("/media"):
                self.instagram_calls.append("container")
                if form.get("media_type") != "REELS" or not (
                    form.get("upload_type") == "resumable" or form.get("video_url")
                ):
                    return 400, {"error": {"message": "Invalid parameter", "code": 100}}
                container_id = str(17900000000000 + len(self.instagram_containers) + 1)
                self.instagram_containers[container_id] = {
                    "caption": form.get("caption", ""),
                    "video_url": form.get("video_url", ""),
                    # Instagram fetches a `video_url` itself, so such a container needs no upload to start processing.
                    "bytes": 1 if form.get("video_url") else 0,
                    "reads": 0,
                    "state": "IN_PROGRESS",
                }
                uri = f"{self.url}/instagram-upload/ig-api-upload/v99.0/{container_id}"
                return 200, {"id": container_id, "uri": uri}
            self.instagram_calls.append("publish")
            container = self.instagram_containers.get(form.get("creation_id", ""))
            if container is None or container["state"] != "FINISHED":
                return 400, {"error": {"message": "Media ID is not available", "code": 9007}}
            media_id = str(18000000000000 + len(self.instagram_media) + 1)
            container["state"] = "PUBLISHED"
            self.instagram_media.insert(
                0,
                {
                    "id": media_id,
                    "caption": container["caption"],
                    "permalink": f"https://www.instagram.com/reel/Fake{media_id[-4:]}/",
                    "timestamp": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S+0000"),
                },
            )
            if self.instagram_publish_replies_lost:
                self.instagram_publish_replies_lost -= 1
                return 500, {"error": {"message": "Service unavailable", "code": 2}}
            return 200, {"id": media_id}

    def _instagram_upload(
        self, container_id: str, authorization: str | None, raw: bytes, path: str = ""
    ) -> tuple[int, dict]:
        if authorization != f"OAuth {FACEBOOK_TOKEN}":
            return 401, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        with self.lock:
            self.instagram_calls.append("upload")
            self.instagram_upload_paths.append(path)
            if self.instagram_upload_refused:
                debug = {"retriable": False, "type": "ProcessingFailedError", "message": "Request processing failed"}
                return 400, {"debug_info": debug}
            container = self.instagram_containers.get(container_id)
            if container is None:
                return 400, {"error": {"message": "Unknown container", "code": 100}}
            container["bytes"] = len(raw)
        return 200, {"success": True}

    def _instagram_read(self, target: str, query: dict) -> tuple[int, dict]:
        """GET a container's status, a media's permalink, or /{ig-user-id}/media."""
        if query.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        if self.instagram_refusal is not None:
            return self._instagram_refused()
        with self.lock:
            if target == INSTAGRAM_USER:
                fields = query.get("fields", "")
                if self.instagram_username_refused and "followers_count" not in fields:
                    return 403, {"error": {"message": "(#10) Requires instagram_basic", "code": 10}}
                reply = {"id": INSTAGRAM_USER, "username": (self.instagram_account or {}).get("username")}
                if "followers_count" in fields and self.instagram_followers is not None:
                    reply["followers_count"] = self.instagram_followers
                return 200, reply
            if target == f"{INSTAGRAM_USER}/insights":
                return self._instagram_insights(query)
            if target.endswith("/insights"):
                return self._instagram_media_insights(target.removesuffix("/insights"), query)
            if target == f"{INSTAGRAM_USER}/media":
                self.instagram_calls.append("media")
                return 200, {"data": [dict(item) for item in self.instagram_media]}
            container = self.instagram_containers.get(target)
            if container is not None:
                self.instagram_calls.append("status")
                if container["state"] == "IN_PROGRESS" and container["bytes"]:
                    container["reads"] += 1
                    if container["reads"] > self.instagram_busy_reads:
                        container["state"] = "ERROR" if self.instagram_container_error else "FINISHED"
                return 200, {"id": target, "status_code": container["state"], "status": container["state"]}
            self.instagram_calls.append("permalink")
            media = next(item for item in self.instagram_media if item["id"] == target)
            return 200, {"id": target, "permalink": media["permalink"]}

    def add_visitor_comment(self, object_id: str, message: str, author: str = "Cô Lan", **fields) -> str:
        """A comment a visitor wrote under a reel (or under a comment, as a reply)."""
        with self.lock:
            comment_id = f"{object_id}_{len(self.facebook_comments) + 1}"
            self.facebook_comments[comment_id] = {
                "object": object_id,
                "message": message,
                "from": {"id": f"user-{len(self.facebook_comments)}", "name": author},
                "edits": 0,
                "hidden": False,
                "created_time": "2026-11-03T07:00:00+0000",
                **fields,
            }
        return comment_id

    def _comment(self, object_id: str, form: dict, create: bool) -> tuple[int, dict]:
        """POST /{reel-id}/comments or /{comment-id}/comments as the Page; POST /{comment-id} edits or hides one."""
        if form.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        with self.lock:
            if self.facebook_comment_refused:
                return 403, {"error": {"message": "(#200) Permissions error", "code": 200}}
            if not create:
                comment = self.facebook_comments[object_id]
                if form.get("is_hidden") == "true":
                    comment["hidden"] = True
                else:
                    comment["message"], comment["edits"] = form["message"], comment["edits"] + 1
                return 200, {"success": True}
            self.facebook_comment_calls += 1
            if self.facebook_comment_error:
                status, code, message = self.facebook_comment_error
                return status, {"error": {"message": message, "code": code}}
            if (
                object_id not in self.reels
                and object_id not in self.facebook_comments
                and object_id not in self.page_posts
            ):
                return 400, {"error": {"message": "Unsupported post request", "code": 100, "error_subcode": 33}}
            comment_id = f"{object_id}_{len(self.facebook_comments) + 1}"
            page = self.facebook_pages[0]
            self.facebook_comments[comment_id] = {
                "object": object_id,
                "message": form["message"],
                "from": {"id": page["id"], "name": page["name"]},
                "edits": 0,
                "hidden": False,
                "created_time": "2026-11-03T07:00:00+0000",
            }
            if self.facebook_comment_replies_lost:
                self.facebook_comment_replies_lost -= 1
                return 500, {"error": {"message": "An unknown error occurred", "code": 1}}
        return 200, {"id": comment_id}

    def _comments(self, object_id: str, query: dict) -> tuple[int, dict]:
        """GET /{id}/comments, newest first, each with its replies' authors as `comments`."""
        if query.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        with self.lock:
            if self.facebook_comment_refused:
                return 403, {"error": {"message": "(#200) Permissions error", "code": 200}}
            if object_id in self.facebook_comments_unreadable or (self.reels.get(object_id) or {}).get("lost"):
                return 400, {
                    "error": {
                        "message": f"Unsupported get request. Object with ID '{object_id}' does not exist, cannot be "
                        "loaded due to missing permissions, or does not support this operation.",
                        "code": 100,
                        "error_subcode": 33,
                    }
                }

            def shown(comment_id: str, comment: dict) -> dict:
                replies = [
                    {"id": reply_id, "from": {"id": reply["from"]["id"]}}
                    for reply_id, reply in self.facebook_comments.items()
                    if reply["object"] == comment_id
                ]
                return {
                    "id": comment_id,
                    "message": comment["message"],
                    "from": comment["from"],
                    "created_time": comment["created_time"],
                    "is_hidden": comment["hidden"],
                    "comments": {"data": replies},
                }

            found = [
                shown(comment_id, comment)
                for comment_id, comment in reversed(self.facebook_comments.items())
                if comment["object"] == object_id
            ]
        return 200, {"data": found}

    def _page_insights(self, page_id: str, query: dict) -> tuple[int, dict]:
        """GET /{page-id}/insights?metric=...&period=day, in the shape Meta documents."""
        if query.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        metric = query.get("metric", "")
        if self.facebook_page_insights_refused:
            return 403, {"error": {"message": "(#200) Requires read_insights permission", "code": 200}}
        if metric in self.facebook_page_metrics_dropped or metric not in self.facebook_page_insights:
            return 400, {"error": {"message": "(#100) The value must be a valid insights metric", "code": 100}}
        values = [{"value": value, "end_time": end} for end, value in self.facebook_page_insights[metric].items()]
        return 200, {
            "data": [{"name": metric, "period": "day", "values": values, "id": f"{page_id}/insights/{metric}"}]
        }

    def _reel_insights(self, video_id: str, query: dict) -> tuple[int, dict]:
        """Video Insights in the shape Meta documents: one entry per metric, its lifetime value in `values`."""
        if query.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        with self.lock:
            self.facebook_insights_calls += 1
            if self.facebook_insights_refused:
                return 403, {"error": {"message": "(#200) Requires read_insights permission", "code": 200}}
            if video_id in self.facebook_insights_gone or self.reels.get(video_id, {}).get("lost"):
                return 400, {"error": {"message": "Unsupported get request", "code": 100, "error_subcode": 33}}
            asked = set(query.get("metric", "").split(","))
            if asked & self.facebook_retired_metrics:
                return 400, {"error": {"message": "(#100) The value must be a valid insights metric", "code": 100}}
            numbers = self.facebook_insights.get(video_id, DEFAULT_REEL_NUMBERS)

        def metric(name: str, value: object) -> dict:
            return {
                "name": name,
                "period": "lifetime",
                "values": [{"value": value}],
                "id": f"{video_id}/insights/{name}",
            }

        data = []
        if "views" in numbers:
            data.append(metric("fb_reels_total_plays", numbers["views"]))
        social = {key.upper(): numbers[key + "s"] for key in ("share", "comment") if key + "s" in numbers}
        if social:
            data.append(metric("post_video_social_actions", social))
        if "reactions" in numbers:
            data.append(metric("post_video_likes_by_reaction_type", {"REACTION_LIKE": numbers["reactions"]}))
        # Meta's names for the rest of the reel's numbers; the retention curve is a breakdown by segment.
        for key, name in (
            ("plays", "blue_reels_play_count"),
            ("replays", "fb_reels_replay_count"),
            ("reach", "post_impressions_unique"),
            ("avg_watch_ms", "post_video_avg_time_watched"),
            ("view_time_ms", "post_video_view_time"),
            ("followers", "post_video_followers"),
            ("retention", "post_video_retention_graph"),
        ):
            if key in numbers:
                data.append(metric(name, numbers[key]))
        # Like Meta, only the metrics asked for come back.
        return 200, {"data": [item for item in data if item["name"] in asked]}

    def _reel_status(self, video_id: str, query: dict) -> tuple[int, dict]:
        if query.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        with self.lock:
            if self.facebook_status_fails:
                self.facebook_status_fails -= 1
                return 400, {"error": {"message": "Application request limit reached", "code": 4}}
            if self.facebook_empty_status:
                return 200, {"id": video_id}
            busy = self.facebook_busy_reads > 0
            self.facebook_busy_reads -= busy
        reel = self.reels.get(video_id)
        if reel is None or reel.get("lost"):
            return GONE
        mode = "rejected" if reel.get("rejected") else "busy" if busy else self.facebook_processing
        publishing = {
            "status": "not_started" if mode == "rejected" else "completed",
            "publish_status": "draft" if mode == "busy" else reel["state"],
        }
        if reel.get("scheduled_publish_time"):
            publishing["publish_time"] = int(reel["scheduled_publish_time"])
        return 200, {
            "id": video_id,
            "status": {
                "video_status": {"error": "error", "rejected": "processing", "busy": "processing"}.get(mode, "ready"),
                "uploading_phase": {"status": "complete" if reel["uploaded"] else "in_progress"},
                "processing_phase": {
                    "error": {"status": "error"},
                    "rejected": {"status": "not_started", "error": {"message": "Resolution too low"}},
                    "busy": {"status": "in_progress"},
                }.get(mode, {"status": "completed"}),
                "publishing_phase": publishing,
            },
        }

    def _delete_reel(self, video_id: str, query: dict) -> tuple[int, dict]:
        if query.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        with self.lock:
            if self.facebook_delete_refusals:
                self.facebook_delete_refusals -= 1
                return 403, {"error": {"message": "Permissions error", "code": 200}}
            if self.reels.pop(video_id, None) is None and self.page_posts.pop(video_id, None) is None:
                return GONE
        return 200, {"success": True}

    def _shopee(self, authorization: str | None, raw: bytes) -> tuple[int, dict]:
        def failed(code: int, message: str) -> tuple[int, dict]:
            return 200, {"errors": [{"message": message, "extensions": {"code": code}}]}

        match = re.fullmatch(r"SHA256 Credential=(\w+), Timestamp=(\d+), Signature=(\w+)", authorization or "")
        if not match or match.group(1) not in self.shopee_apps:
            return failed(10020, "Invalid Authorization Header")
        app_id, timestamp, signature = match.groups()
        payload = raw.decode()
        expected = hashlib.sha256(f"{app_id}{timestamp}{payload}{self.shopee_apps[app_id]}".encode()).hexdigest()
        if signature != expected or abs(time.time() - int(timestamp)) > 600:
            return failed(10020, "Invalid Signature")
        query = json.loads(payload)["query"]
        with self.lock:
            self.shopee_queries.append(query)
        if self.shopee_mode == "rate_limit":
            return failed(10030, "Rate limit exceeded")
        if self.shopee_mode == "error500":
            return 500, {"error": "server"}
        if "productOfferV2" in query:
            item = re.search(r"itemId: (\d+)", query)
            if item:
                item_id = int(item.group(1))
                if item_id in self.shopee_items:
                    node = self.shopee_items[item_id]
                else:
                    # Any other item is offered too, so E2E can paste a product link the fake has never seen.
                    node = next(
                        (n for nodes in self.shopee_offers.values() for n in nodes if n["itemId"] == item_id),
                        shopee_offer(item_id, f"Sản phẩm Shopee {item_id}"),
                    )
                return 200, {"data": {"productOfferV2": {"nodes": [node] if node else []}}}
            keyword = json.loads(re.search(r'keyword: ("(?:[^"\\]|\\.)*")', query).group(1))
            nodes = self.shopee_offers.get(keyword)
            return 200, {"data": {"productOfferV2": {"nodes": default_offers(keyword) if nodes is None else nodes}}}
        if "generateShortLink" in query:
            origin = json.loads(re.search(r'originUrl: ("(?:[^"\\]|\\.)*")', query).group(1))
            sub_ids = json.loads(re.search(r"subIds: (\[[^\]]*\])", query).group(1))
            link = f"https://s.shopee.vn/fake{len(self.shopee_links) + 1}"
            with self.lock:
                self.shopee_links.append({"origin": origin, "sub_ids": sub_ids, "link": link})
            return 200, {"data": {"generateShortLink": {"shortLink": link}}}
        if "conversionReport" in query:
            nodes = self.shopee_conversions
            return 200, {"data": {"conversionReport": {"nodes": nodes, "pageInfo": {"hasNextPage": False}}}}
        return failed(10010, "Unknown query")

    # --- TikTok ---

    def _page_reels(self, page_id: str, query: dict) -> tuple[int, dict]:
        if query.get("access_token") != FACEBOOK_TOKEN:
            return 400, {"error": {"message": "Invalid OAuth access token", "code": 190}}
        since = int(query.get("since") or 0)
        with self.lock:
            self.page_reels_calls += 1
            if self.page_reels_error:
                return 500, {"error": {"message": "An unknown error has occurred.", "code": 1}}
            rows = list(self.page_reels.get(page_id, []))

        def created(row: dict) -> int:
            return int(datetime.strptime(row["created_time"], "%Y-%m-%dT%H:%M:%S%z").timestamp())

        return 200, {"data": [row for row in rows if created(row) >= since]}

    def _youtube_videos(self, query: dict) -> tuple[int, dict]:
        if query.get("key") != YOUTUBE_KEY:
            return 400, {"error": {"code": 400, "errors": [{"reason": "keyInvalid"}]}}
        ids = [one for one in query.get("id", "").split(",") if one]
        with self.lock:
            self.youtube_calls.append(ids)
            if self.youtube_error is not None:
                return self.youtube_error, {
                    "error": {"code": self.youtube_error, "errors": [{"reason": "quotaExceeded"}]}
                }
            items = []
            for one in ids:
                if one in self.youtube_gone:
                    continue
                video = {"views": 321, "likes": 12, "comments": 3, "published_at": "2026-11-14T03:00:00Z"}
                video |= self.youtube_videos.get(one, {})
                items.append(
                    {
                        "id": one,
                        "snippet": {
                            "publishedAt": video["published_at"],
                            "channelId": video.get("channel_id", "UCabcdefghijklmnopqrstuv"),
                            "title": video.get("title", "Video"),
                        },
                        "statistics": {
                            "viewCount": str(video["views"]),
                            "likeCount": str(video["likes"]),
                            "commentCount": str(video["comments"]),
                        },
                        "contentDetails": {"duration": video.get("duration", "PT30S")},
                    }
                )
        return 200, {"items": items}

    @staticmethod
    def _google_failed(status: int, reason: str) -> tuple[int, dict]:
        return status, {"error": {"code": status, "message": reason, "errors": [{"reason": reason}]}}

    def _google_token(self, form: dict) -> tuple[int, dict]:
        if form.get("client_id") != GOOGLE_CLIENT_ID or form.get("client_secret") != GOOGLE_CLIENT_SECRET:
            return 401, {"error": "invalid_client", "error_description": "The OAuth client was not found."}
        with self.lock:
            if form.get("grant_type") == "authorization_code":
                channel = self.google_codes.get(form.get("code", ""))
                if channel is None or not form.get("redirect_uri"):
                    return 400, {"error": "invalid_grant", "error_description": "Bad Request"}
                refresh = f"g-refresh-{self.google_token_count + 1}"
                self.google_refresh[refresh] = channel
            elif form.get("grant_type") == "refresh_token":
                channel = self.google_refresh.get(form.get("refresh_token", ""))
                if channel is None:
                    return 400, {"error": "invalid_grant", "error_description": "Token has been expired or revoked."}
                refresh = None  # Google keeps the refresh token: a refresh answers without one
            else:
                return 400, {"error": "unsupported_grant_type"}
            self.google_token_count += 1
            access = f"g-access-{self.google_token_count}"
            self.google_access[access] = channel
        answer = {
            "access_token": access,
            "expires_in": self.google_expires_in,
            "scope": "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly",
            "token_type": "Bearer",
        }
        return 200, answer | ({"refresh_token": refresh} if refresh else {})

    def _google_revoke(self, form: dict) -> tuple[int, dict]:
        token = form.get("token", "")
        with self.lock:
            self.google_revoked.append(token)
            channel = self.google_refresh.pop(token, None)
            for access in [key for key, value in self.google_access.items() if value == channel]:
                self.google_access.pop(access)
        return 200, {}

    def _google_channel(self, authorization: str | None) -> str | None:
        return self.google_access.get((authorization or "").removeprefix("Bearer "))

    def _youtube_mine(self, authorization: str | None) -> tuple[int, dict]:
        channel = self._google_channel(authorization)
        if channel is None:
            return self._google_failed(401, "authError")
        info = self.youtube_channels[channel]
        return 200, {"items": [{"id": channel, "snippet": {"title": info["title"], "customUrl": info["customUrl"]}}]}

    def _youtube_upload_start(self, authorization: str | None, query: dict, size: str, body: dict):
        channel = self._google_channel(authorization)
        if channel is None:
            return (*self._google_failed(401, "authError"), {})
        if query.get("uploadType") != "resumable" or not size.isdigit():
            return (*self._google_failed(400, "badRequest"), {})
        if self.youtube_upload_error:
            return (*self._google_failed(403, self.youtube_upload_error), {})
        with self.lock:
            self.youtube_upload_calls.append("init")
            session = f"s{len(self.youtube_uploads) + 1}"
            self.youtube_uploads[session] = {
                "channel": channel,
                "body": body,
                "size": int(size),
                "bytes": 0,
                "video": None,
            }
        return 200, {}, {"Location": f"{self.url}/youtube-upload/session/{session}"}

    @staticmethod
    def _youtube_video(upload: dict) -> dict:
        return {
            "id": upload["video"],
            "snippet": upload["body"].get("snippet", {}),
            "status": {**upload["body"].get("status", {}), "uploadStatus": "uploaded"},
        }

    def _youtube_upload_send(self, session: str, authorization: str | None, content_range: str, raw: bytes):
        upload = self.youtube_uploads.get(session)
        if upload is None:
            return 404, {"error": "not found"}, {}
        if self._google_channel(authorization) != upload["channel"]:
            return (*self._google_failed(401, "authError"), {})
        with self.lock:
            if content_range.startswith("bytes */"):
                self.youtube_upload_calls.append("query")
                if upload["video"]:
                    return 200, self._youtube_video(upload), {}
                return 308, {}, ({"Range": f"bytes=0-{upload['bytes'] - 1}"} if upload["bytes"] else {})
            self.youtube_upload_calls.append("send")
            start = 0
            if content_range:
                match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", content_range)
                if not match or int(match.group(2)) - int(match.group(1)) + 1 != len(raw):
                    return 400, {"error": "bad Content-Range"}, {}
                start = int(match.group(1))
            if start != upload["bytes"]:
                return 400, {"error": "resumed from the wrong byte"}, {}
            if self.youtube_upload_cuts > 0:
                self.youtube_upload_cuts -= 1
                upload["bytes"] += len(raw) // 2
                return 503, {"error": "backend error"}, {}
            upload["bytes"] += len(raw)
            if upload["bytes"] != upload["size"]:
                return 400, {"error": "size mismatch"}, {}
            done = sum(1 for one in self.youtube_uploads.values() if one["video"])
            upload["video"] = f"ytUp{done + 1:07d}"
            return 200, self._youtube_video(upload), {}

    @staticmethod
    def _oembed_default(url: str) -> dict:
        path = urllib.parse.urlsplit(url).path
        if path.startswith("/@") and "/video/" in path:
            return {"title": "Video", "author_unique_id": path[2:].split("/", 1)[0].lower()}
        return {"title": "Video", "author_url": "https://www.youtube.com/@anngon"}

    @staticmethod
    def _tiktok_failed(status: int, code: str, message: str) -> tuple[int, dict]:
        return status, {"error": {"code": code, "message": message, "log_id": "fake-log"}}

    def _tiktok_tokens(self, open_id: str) -> dict:
        with self.lock:
            self.tiktok_token_count += 1
            access = f"tt-access-{self.tiktok_token_count}"
            refresh = f"tt-refresh-{self.tiktok_token_count}"
            self.tiktok_access[access] = open_id
            self.tiktok_refresh[refresh] = open_id
        return {
            "open_id": open_id,
            "scope": self.tiktok_scope,
            "access_token": access,
            "expires_in": self.tiktok_expires_in,
            "refresh_token": refresh,
            "refresh_expires_in": 31536000,
            "token_type": "Bearer",
        }

    def _tiktok_token(self, form: dict) -> tuple[int, dict]:
        if form.get("client_key") != TIKTOK_CLIENT_KEY or form.get("client_secret") != TIKTOK_CLIENT_SECRET:
            return 200, {"error": "invalid_client", "error_description": "Client key or secret is wrong"}
        if form.get("grant_type") == "authorization_code":
            open_id = self.tiktok_codes.get(form.get("code", ""))
            if open_id is None or not form.get("redirect_uri"):
                return 200, {"error": "invalid_grant", "error_description": "Authorization code is expired."}
            return 200, self._tiktok_tokens(open_id)
        if form.get("grant_type") == "refresh_token":
            with self.lock:
                # TikTok rotates the refresh token: the one just used stops working.
                open_id = self.tiktok_refresh.pop(form.get("refresh_token", ""), None)
            if open_id is None:
                return 200, {"error": "invalid_grant", "error_description": "Refresh token is invalid or expired."}
            return 200, self._tiktok_tokens(open_id)
        return 200, {"error": "unsupported_grant_type", "error_description": "grant_type"}

    def _tiktok_revoke(self, form: dict) -> tuple[int, dict]:
        with self.lock:
            self.tiktok_revoked.append(form.get("token", ""))
            self.tiktok_access.pop(form.get("token", ""), None)
        return 200, {}

    def _tiktok_user(self, authorization: str | None) -> str | None:
        return self.tiktok_access.get((authorization or "").removeprefix("Bearer "))

    def _tiktok_api(self, path: str, authorization: str | None, body: dict) -> tuple[int, dict]:
        open_id = self._tiktok_user(authorization)
        if open_id is None:
            return self._tiktok_failed(401, "access_token_invalid", "The access token is invalid or not found.")
        ok = {"code": "ok", "message": "", "log_id": "fake-log"}
        if path == "/v2/video/query/":
            if "video.list" not in self.tiktok_scope.split(","):
                return self._tiktok_failed(401, "scope_not_authorized", "The user did not authorize video.list")
            ids = (body.get("filters") or {}).get("video_ids") or []
            with self.lock:
                videos = [
                    {
                        "id": one,
                        "create_time": 1763089200,
                        "view_count": 500,
                        "like_count": 40,
                        "comment_count": 6,
                        "share_count": 2,
                    }
                    | self.tiktok_videos.get(one, {})
                    for one in ids[:20]
                    if one not in self.tiktok_videos_gone
                ]
            return 200, {"data": {"videos": videos, "cursor": 0, "has_more": False}, "error": ok}
        if path == "/v2/post/publish/creator_info/query/":
            user = self.tiktok_users[open_id]
            return 200, {
                "data": {
                    "creator_username": user["username"],
                    "creator_nickname": user["display_name"],
                    "privacy_level_options": list(self.tiktok_privacy_options),
                    "comment_disabled": False,
                    "duet_disabled": False,
                    "stitch_disabled": True,
                    "max_video_post_duration_sec": 600,
                },
                "error": ok,
            }
        if path in ("/v2/post/publish/inbox/video/init/", "/v2/post/publish/video/init/"):
            if self.tiktok_init_error == "rate_limit_exceeded":
                return self._tiktok_failed(429, "rate_limit_exceeded", "Too many requests")
            if self.tiktok_init_error:
                return self._tiktok_failed(403, self.tiktok_init_error, "Refused")
            direct = path == "/v2/post/publish/video/init/"
            post_info = body.get("post_info") or {}
            if direct and post_info.get("privacy_level") not in self.tiktok_privacy_options:
                return self._tiktok_failed(400, "privacy_level_option_mismatch", "privacy_level is not an option")
            if direct and self.tiktok_unaudited and post_info.get("privacy_level") != "SELF_ONLY":
                return self._tiktok_failed(
                    403,
                    "unaudited_client_can_only_post_to_private_accounts",
                    "Please review our integration guidelines at https://developers.tiktok.com/doc/content-sharing-guidelines/",
                )
            with self.lock:
                publish_id = f"v_pub_file~v2-{len(self.tiktok_posts) + 1}"
                self.tiktok_posts[publish_id] = {
                    "mode": "direct" if direct else "draft",
                    "open_id": open_id,
                    "post_info": post_info,
                    "source_info": body.get("source_info") or {},
                    "bytes": 0,
                    "reads": 0,
                }
            upload_url = f"{self.url}/tiktok-upload/{publish_id}"
            return 200, {"data": {"publish_id": publish_id, "upload_url": upload_url}, "error": ok}
        if path == "/v2/post/publish/status/fetch/":
            post = self.tiktok_posts.get(body.get("publish_id", ""))
            if post is None:
                return self._tiktok_failed(400, "invalid_publish_id", "publish_id does not exist")
            size = post["source_info"].get("video_size") or 0
            with self.lock:
                post["reads"] += 1
                reads = post["reads"]
            if post["bytes"] < size:
                status = "PROCESSING_UPLOAD"
            elif reads <= self.tiktok_busy_reads:
                status = "PROCESSING_DOWNLOAD"
            elif self.tiktok_post_fails or post.get("failed"):
                # FAILED is final for that publish_id, as on TikTok.
                post["failed"] = True
                status = "FAILED"
            else:
                status = "PUBLISH_COMPLETE" if post["mode"] == "direct" else "SEND_TO_USER_INBOX"
            data = {"status": status, "uploaded_bytes": post["bytes"]}
            if status == "FAILED":
                data["fail_reason"] = "video_pull_failed"
            return 200, {"data": data, "error": ok}
        return self._tiktok_failed(404, "not_found", "Unknown path")

    def _tiktok_upload(self, publish_id: str, content_range: str, raw: bytes) -> tuple[int, dict]:
        post = self.tiktok_posts.get(publish_id)
        if post is None:
            return 404, {"error": "not found"}
        with self.lock:
            if self.tiktok_upload_fails > 0:
                self.tiktok_upload_fails -= 1
                return 500, {"error": "upload failed"}
        match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", content_range or "")
        if not match or int(match.group(2)) - int(match.group(1)) + 1 != len(raw):
            return 400, {"error": "bad Content-Range"}
        with self.lock:
            post["bytes"] += len(raw)
        complete = post["bytes"] >= int(match.group(3))
        return (201 if complete else 206), {}

    def _image(self, name: str) -> bytes:
        with self.lock:
            self.image_downloads.append(name)
        digest = hashlib.sha1(name.encode()).digest()
        buffer = io.BytesIO()
        Image.new("RGB", (720, 1280), (digest[0], digest[1], digest[2])).save(buffer, "JPEG", quality=90)
        return buffer.getvalue()

    def _handler(self):
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _send(
                self, status: int, body: object, content_type: str = "application/json", headers: dict | None = None
            ) -> None:
                data = (
                    body
                    if isinstance(body, bytes)
                    else (body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode())
                )
                if isinstance(body, str):
                    content_type = "text/plain; charset=utf-8"
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(data)))
                for name, value in (headers or {}).items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length)
                path = urllib.parse.urlsplit(self.path).path
                if path.startswith("/telegram/bot"):
                    self._send(*fake._telegram(path, self.headers.get("Content-Type", ""), raw))
                    return
                if path.startswith("/instagram-upload/"):
                    container_id = path.rsplit("/", 1)[1]
                    self._send(*fake._instagram_upload(container_id, self.headers.get("Authorization"), raw, path))
                    return
                if path.startswith("/facebook/") and path.split("/")[2] == INSTAGRAM_USER:
                    form = dict(urllib.parse.parse_qsl(raw.decode()))
                    self._send(*fake._instagram_post(path.removeprefix("/facebook/"), form))
                    return
                if path.startswith("/facebook-upload/"):
                    reel = fake.reels[path.removeprefix("/facebook-upload/")]
                    if self.headers.get("Authorization") != f"OAuth {FACEBOOK_TOKEN}":
                        self._send(401, {"error": {"message": "Invalid OAuth access token", "code": 190}})
                        return
                    reel["uploaded"], reel["bytes"] = True, len(raw)
                    self._send(200, {"success": True})
                    return
                if path.startswith("/facebook/") and path.endswith("/thumbnails"):
                    video_id = path.removeprefix("/facebook/").removesuffix("/thumbnails")
                    self._send(*fake._reel_cover(video_id, self.headers.get("Content-Type", ""), raw))
                    return
                if path.startswith("/facebook/") and path.endswith("/photos"):
                    message = BytesParser(policy=email_policy.default).parsebytes(
                        f"Content-Type: {self.headers.get('Content-Type', '')}\r\n\r\n".encode() + raw
                    )
                    parts = {
                        part.get_param("name", header="content-disposition"): part for part in message.iter_parts()
                    }
                    form = {
                        name: part.get_payload(decode=True).decode()  # UTF-8, as Facebook reads a field
                        for name, part in parts.items()
                        if name != "source"
                    }
                    photo = parts["source"].get_payload(decode=True) if "source" in parts else None
                    self._send(*fake._page_post(path.split("/")[2], "photos", form, photo))
                    return
                if path.startswith("/facebook/") and path.endswith("/feed"):
                    form = dict(urllib.parse.parse_qsl(raw.decode()))
                    self._send(*fake._page_post(path.split("/")[2], "feed", form, None))
                    return
                if path.startswith("/facebook/") and path.endswith("/comments"):
                    form = dict(urllib.parse.parse_qsl(raw.decode()))
                    self._send(*fake._comment(path.removeprefix("/facebook/").removesuffix("/comments"), form, True))
                    return
                if path.startswith("/facebook/") and path.removeprefix("/facebook/") in fake.facebook_comments:
                    form = dict(urllib.parse.parse_qsl(raw.decode()))
                    self._send(*fake._comment(path.removeprefix("/facebook/"), form, False))
                    return
                if path.startswith("/facebook/"):
                    form = dict(urllib.parse.parse_qsl(raw.decode()))
                    self._send(*fake._reels_call(path.split("/")[2], form))
                    return
                if path == "/openverse/v1/auth_tokens/token/":
                    form = dict(urllib.parse.parse_qsl(raw.decode()))
                    self._send(*fake._openverse_token(form))
                    return
                if path == "/v1/speech-to-text":
                    self._send(
                        *fake._speech_to_text(self.headers.get("xi-api-key"), self.headers.get("Content-Type", ""), raw)
                    )
                    return
                if path == "/google-sheets/token":
                    self._send(*fake._sheet_token(dict(urllib.parse.parse_qsl(raw.decode()))))
                    return
                if path == "/shopee/graphql":
                    self._send(*fake._shopee(self.headers.get("Authorization"), raw))
                    return
                if path in ("/google/token", "/google/revoke"):
                    form = dict(urllib.parse.parse_qsl(raw.decode()))
                    self._send(*(fake._google_token(form) if path == "/google/token" else fake._google_revoke(form)))
                    return
                if path == "/youtube-upload/videos":
                    status, reply, headers = fake._youtube_upload_start(
                        self.headers.get("Authorization"),
                        dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query)),
                        self.headers.get("X-Upload-Content-Length", ""),
                        json.loads(raw or b"{}"),
                    )
                    self._send(status, reply, headers=headers)
                    return
                if path.startswith("/tiktok/"):
                    target = path.removeprefix("/tiktok")
                    with fake.lock:
                        fake.tiktok_calls.append(target)
                    if target == "/v2/oauth/token/":
                        self._send(*fake._tiktok_token(dict(urllib.parse.parse_qsl(raw.decode()))))
                    elif target == "/v2/oauth/revoke/":
                        self._send(*fake._tiktok_revoke(dict(urllib.parse.parse_qsl(raw.decode()))))
                    else:
                        body = json.loads(raw or b"{}")
                        self._send(*fake._tiktok_api(target, self.headers.get("Authorization"), body))
                    return
                body = json.loads(raw or b"{}")
                if path == "/v1/messages":
                    self._send(*fake._claude(body))
                elif path == "/openai/v1/chat/completions":
                    self._send(*fake._chat(self.headers.get("Authorization"), body))
                elif path.startswith("/gemini/v1beta/models/"):
                    self._send(*fake._image_gen(self.headers.get("x-goog-api-key"), body))
                elif path == "/cloudflare/client/v4/graphql":
                    self._send(*fake._cf_graphql(self.headers.get("Authorization"), body))
                elif path.startswith("/cloudflare/client/v4/accounts/") and "/ai/run/" in path and "inpaint" in path:
                    status, reply = fake._cf_inpaint(self.headers.get("Authorization"), body)
                    self._send(status, reply, "image/png" if isinstance(reply, bytes) else "application/json")
                elif path.startswith("/cloudflare/client/v4/accounts/") and "/ai/run/" in path:
                    self._send(*fake._cf_image_gen(self.headers.get("Authorization"), body))
                elif path.startswith("/v1/text-to-speech/"):
                    timed = path.endswith("/with-timestamps")
                    status, reply = fake._tts(
                        path.removeprefix("/v1/text-to-speech/").removesuffix("/with-timestamps"),
                        self.headers.get("xi-api-key"),
                        body,
                    )
                    if timed and isinstance(reply, bytes):
                        reply = fake._tts_timed(str(body.get("text", "")), reply)
                    self._send(status, reply, "audio/mpeg" if isinstance(reply, bytes) else "application/json")
                elif path == "/gemini/v1beta/interactions":
                    self._send(*fake._gemini_speech(self.headers.get("x-goog-api-key"), body))
                elif path == "/vieneu/api/v1/audio/speech":
                    status, reply = fake._vieneu_speech(self.headers.get("Authorization"), body)
                    self._send(status, reply, "audio/mpeg" if isinstance(reply, bytes) else "application/json")
                elif path == "/google-tts/v1/text:synthesize":
                    self._send(*fake._google_speech(self.headers.get("X-Goog-Api-Key"), body))
                else:
                    self._send(404, {"error": "not found"})

            def do_PUT(self):
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length)
                path = urllib.parse.urlsplit(self.path).path
                if path.startswith("/youtube-upload/session/"):
                    status, reply, headers = fake._youtube_upload_send(
                        path.removeprefix("/youtube-upload/session/"),
                        self.headers.get("Authorization"),
                        self.headers.get("Content-Range", ""),
                        raw,
                    )
                    self._send(status, reply, headers=headers)
                    return
                if path.startswith("/tiktok-upload/"):
                    publish_id = path.removeprefix("/tiktok-upload/")
                    with fake.lock:
                        fake.tiktok_calls.append("upload")
                    self._send(*fake._tiktok_upload(publish_id, self.headers.get("Content-Range", ""), raw))
                else:
                    self._send(404, {"error": "not found"})

            def do_DELETE(self):
                parts = urllib.parse.urlsplit(self.path)
                if parts.path.startswith("/facebook/"):
                    query = dict(urllib.parse.parse_qsl(parts.query))
                    self._send(*fake._delete_reel(parts.path.removeprefix("/facebook/"), query))
                else:
                    self._send(404, {"error": "not found"})

            def do_HEAD(self):
                path = urllib.parse.urlsplit(self.path).path
                target = fake.shopee_short_links.get(path.removeprefix("/shopee-short/"))
                if path.startswith("/shopee-short/") and target:
                    self.send_response(301)
                    self.send_header("Location", target)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                else:
                    self.send_response(404)
                    self.send_header("Content-Length", "0")
                    self.end_headers()

            def do_GET(self):
                parts = urllib.parse.urlsplit(self.path)
                if parts.path == "/health":
                    self._send(200, {"ok": True})
                elif parts.path.startswith("/google-sheets/v4/"):
                    query = dict(urllib.parse.parse_qsl(parts.query))
                    self._send(*fake._sheet_values(self.headers.get("Authorization"), parts.path, query))
                elif parts.path == "/changelog.json":
                    self._send(*((200, fake.changelog) if fake.changelog is not None else (404, {})))
                elif parts.path == "/v1/voices":
                    self._send(*fake._voices(self.headers.get("xi-api-key")))
                elif parts.path == "/v1/user/subscription":
                    self._send(*fake._subscription(self.headers.get("xi-api-key")))
                elif parts.path == "/vieneu/api/v1/voices":
                    self._send(*fake._vieneu_voices(dict(urllib.parse.parse_qsl(parts.query))))
                elif parts.path == "/google-tts/v1/voices":
                    query = dict(urllib.parse.parse_qsl(parts.query))
                    self._send(*fake._google_voices(self.headers.get("X-Goog-Api-Key"), query))
                elif parts.path == "/v1/models":
                    # The Anthropic SDK sends the key as a bearer token; older clients use x-api-key.
                    bearer = (self.headers.get("Authorization") or "").removeprefix("Bearer ")
                    self._send(*fake._models(None, self.headers.get("x-api-key") or bearer))
                elif parts.path == "/openai/v1/models":
                    self._send(*fake._models(self.headers.get("Authorization"), None))
                elif parts.path.startswith("/facebook/"):
                    query = dict(urllib.parse.parse_qsl(parts.query))
                    target = parts.path.removeprefix("/facebook/")
                    page_ids = {page["id"] for page in fake.facebook_pages}
                    if fake.is_instagram(target.split("/")[0]):
                        self._send(*fake._instagram_read(target, query))
                    elif target.endswith(("/video_reels", "/videos")) and target.split("/")[0] in page_ids:
                        self._send(*fake._page_reels(target.split("/")[0], query))
                    elif target in ("me", "me/accounts"):
                        self._send(*fake._me(target, query))
                    elif target.endswith(("/feed", "/scheduled_posts")):
                        self._send(*fake._page_feed(target.rsplit("/", 1)[1], query))
                    elif target.endswith("/insights") and target.removesuffix("/insights") in fake.page_posts:
                        self._send(*fake._page_post_insights(target.removesuffix("/insights"), query))
                    elif target in fake.page_posts:
                        self._send(*fake._page_post_read(target, query))
                    elif target in {page["id"] for page in fake.facebook_pages}:
                        self._send(*fake._page_info(target, query))
                    elif target.endswith("/insights"):
                        self._send(*fake._page_insights(target.removesuffix("/insights"), query))
                    elif target.endswith("/comments"):
                        self._send(*fake._comments(target.removesuffix("/comments"), query))
                    elif target.endswith("/video_insights"):
                        self._send(*fake._reel_insights(target.removesuffix("/video_insights"), query))
                    else:
                        self._send(*fake._reel_status(target, query))
                elif parts.path == "/youtube/v3/channels":
                    self._send(*fake._youtube_mine(self.headers.get("Authorization")))
                elif parts.path == "/youtube/v3/videos":
                    self._send(*fake._youtube_videos(dict(urllib.parse.parse_qsl(parts.query))))
                elif parts.path in ("/oembed/tiktok", "/oembed/youtube"):
                    url = dict(urllib.parse.parse_qsl(parts.query)).get("url", "")
                    with fake.lock:
                        fake.oembed_calls.append(url)
                        answer = None if url in fake.oembed_gone else fake.oembed.get(url) or fake._oembed_default(url)
                    self._send(200, answer) if answer is not None else self._send(404, {"error": "not found"})
                elif parts.path == "/api/videos/":
                    self._send(*fake._pixabay_videos(dict(urllib.parse.parse_qsl(parts.query))))
                elif parts.path == "/pexels/videos/search":
                    query = dict(urllib.parse.parse_qsl(parts.query))
                    self._send(*fake._pexels_videos(query, self.headers.get("Authorization")))
                elif parts.path.startswith("/clips/"):
                    self._send(200, fake._clip(parts.path.removeprefix("/clips/")), "video/mp4")
                elif parts.path == "/api/":
                    self._send(*fake._pixabay(dict(urllib.parse.parse_qsl(parts.query))))
                elif parts.path == "/pexels/v1/search":
                    query = dict(urllib.parse.parse_qsl(parts.query))
                    self._send(*fake._pexels(query, self.headers.get("Authorization")))
                elif parts.path == "/openverse/v1/images/":
                    authorized = self.headers.get("Authorization") == f"Bearer {OPENVERSE_TOKEN}"
                    self._send(*fake._openverse(dict(urllib.parse.parse_qsl(parts.query)), authorized))
                elif parts.path == "/wikimedia/w/api.php":
                    query = dict(urllib.parse.parse_qsl(parts.query))
                    self._send(*fake._wikimedia(query, self.headers.get("User-Agent", "")))
                elif parts.path == "/unsplash/search/photos":
                    query = dict(urllib.parse.parse_qsl(parts.query))
                    self._send(*fake._unsplash(query, self.headers.get("Authorization")))
                elif parts.path.startswith("/unsplash/photos/") and parts.path.endswith("/download"):
                    name = parts.path.removeprefix("/unsplash/photos/").removesuffix("/download")
                    self._send(*fake._unsplash_download(name, self.headers.get("Authorization")))
                elif parts.path == "/tiktok/v2/user/info/":
                    with fake.lock:
                        fake.tiktok_calls.append("/v2/user/info/")
                    open_id = fake._tiktok_user(self.headers.get("Authorization"))
                    if open_id is None:
                        self._send(*fake._tiktok_failed(401, "access_token_invalid", "The access token is invalid."))
                    else:
                        fields = dict(urllib.parse.parse_qsl(parts.query)).get("fields", "").split(",")
                        # Like TikTok: user.info.basic (the app's only user scope) reads these fields; any other
                        # (username needs user.info.profile) is refused for the whole call.
                        if not set(fields) <= TIKTOK_BASIC_FIELDS:
                            self._send(
                                *fake._tiktok_failed(
                                    401, "scope_not_authorized", "The user did not authorize the scope required."
                                )
                            )
                        else:
                            user = {name: value for name, value in fake.tiktok_users[open_id].items() if name in fields}
                            ok = {"code": "ok", "message": "", "log_id": "fake-log"}
                            self._send(200, {"data": {"user": user}, "error": ok})
                elif parts.path.startswith("/img/"):
                    self._send(200, fake._image(parts.path.removeprefix("/img/").removesuffix(".jpg")), "image/jpeg")
                else:
                    self._send(404, {"error": "not found"})

        return Handler


if __name__ == "__main__":
    services = FakeServices(int(sys.argv[1]))
    # E2E videos stay short so the render finishes quickly.
    services.default_seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    print(f"Fake Claude/Pixabay/ElevenLabs/Gemini/Facebook on {services.url}", flush=True)
    services.server.serve_forever()
