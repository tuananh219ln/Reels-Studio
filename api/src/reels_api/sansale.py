"""The data of a "Săn Sale" video: an episode of `remotion/sansale/` (its `Episode` type, docs/decisions/2026-12-05-sansale-video-kind.md).

A video has a `kind` (`videos.kind`): "chia-canh" is every video made of scenes; "sansale-buildpc" and "sansale-review"
are made from one episode object, kept in `videos.sansale`, and rendered by the Remotion template. The keys here are the
template's own (camelCase), so the render job can pass the object to Remotion as it is.

This module only checks and fingerprints the data and lists what is wrong with it; it touches no database and no file.
"""

import hashlib
import json
import re
import secrets
from datetime import UTC, datetime, timedelta

from . import sansale_intro, sansale_review_checks
from .errors import ApiError

KINDS = ("chia-canh", "sansale-buildpc", "sansale-review")
DEFAULT_KIND = "chia-canh"
SANSALE_KINDS = ("sansale-buildpc", "sansale-review")

# The template's ten colour sets (themes.ts) and its swappable styles (SPEC.md section 8).
THEMES = (
    "doNeon",
    "cyberTim",
    "hoPhach",
    "bangLanh",
    "synthwave",
    "matrix",
    "vangDen",
    "hoangHon",
    "aurora",
    "tokyo",
)
VARIANTS = {
    "hook": ("slam", "slide", "scramble", "depth"),
    "product": ("tilt", "specs", "orbit", "blueprint"),
    "price": ("slot", "bars", "tag"),
    "outro": ("teaser", "poll", "cta"),
}
TRANSITIONS = ("glitch", "stripes", "iris", "blinds")
# The "Tính năng" scenes of a Build PC episode (docs/decisions/2026-12-06-sansale-features.md; episodes.ts holds the same frames).
FEATURE_STYLES = ("zoom", "callout", "split")
FEATURE_ICONS = ("wifi", "ram", "vrm", "m2", "pcie", "fan", "size", "power", "none")
FEATURES_MAX = 3  # a Build PC episode
REVIEW_FEATURES_MAX = 5  # a review (docs/decisions/2026-12-08-review-five-features.md)
SHOP_MAX = 60  # characters of the shop's name
REVIEW_MIN_SECONDS, REVIEW_MAX_SECONDS = 25, 50  # a review shorter or longer than this only warns
FEATURE_LABEL_MAX = 16
CON_LEVELS = (
    "nhẹ",
    "vừa",
    "đáng cân nhắc",
)  # how much a con matters (docs/decisions/2026-12-09-review-notfit-levels.md)
NOT_FIT_MAX = 2
FEATURE_SOURCE_MAX = 60  # where a feature's picture or clip came from (the person who approves checks it)
STAR_FEATURES_MAX = 2  # "tính năng ăn tiền": a longer scene with bigger words
FEATURE_SUB_WORDS = 4
CAPTION_WORDS = 20
FIT_TAGS_MAX = 3
FEATURE_FRAMES, FEATURE_LONG_FRAMES, FIT_FRAMES = 96, 120, 90
EXTRA_MAX_FRAMES = 14 * 30  # the scenes between the price and the progress board: longer than this only warns
# "own_photo": each feature scene shows its own picture, or its words alone. "legacy": the scenes made before, over the
# product's picture (docs/decisions/2026-12-07-sansale-scene-photos.md).
FEATURE_MODES = ("own_photo", "legacy")
FEATURE_ID = re.compile(r"^f_[a-z0-9]{4,12}$")
PHOTO_QUERY_MAX = 120
ARTS = (
    "main",
    "cpu",
    "ram",
    "ssd",
    "keyboard",
    "none",
)  # "none": a part with no drawing yet, a neutral frame with its name
SLOTS = ("MAINBOARD", "CPU", "GPU", "RAM", "SSD", "PSU", "COOLER", "CASE")

HOOK_LINE_MAX = 14  # characters of a hook line in the template's wide font
SPEC_MAX = 26  # characters of a spec, a pro or a con
PRICE_MAX_AGE = timedelta(hours=24)  # a price older than this is shown as "cần kiểm tra"


def clean_link(value: object) -> str:
    """The member's own affiliate link of the product ("" for none); `invalid` when it is not a web address."""
    link = " ".join(str(value or "").split())
    if not link:
        return ""
    if len(link) > 500 or not re.fullmatch(r"https?://\S+", link):
        raise invalid("Link affiliate phải là địa chỉ web bắt đầu bằng http:// hoặc https://, tối đa 500 ký tự")
    return link


def buy_link_of(video) -> str:
    """The link typed for the video's product ("" for none): the pinned comment says "Săn tại đây: <link>" with it."""
    return ((video.sansale or {}).get("episode") or {}).get("buy_link") or ""


def clean_shop(value: object) -> str:
    """The shop's name on one line, or "" when there is none."""
    return " ".join(str(value or "").split())[:SHOP_MAX]


def invalid(message: str) -> ApiError:
    return ApiError(422, "invalid_sansale", message)


def _text(value, what: str, longest: int, *, empty: bool = False) -> str:
    text = " ".join(str(value if value is not None else "").split())
    if not text and not empty:
        raise invalid(f"Hãy nhập {what}")
    if len(text) > longest:
        raise invalid(f"{what[0].upper() + what[1:]} dài quá {longest} ký tự")
    return text


def _price(value, what: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1000 <= value <= 1_000_000_000:
        raise invalid(f"Hãy nhập {what} bằng số đồng, từ 1.000 đến 1.000.000.000")
    return value


def _list(value, what: str, count: int | tuple[int, int], longest: int, *, empty: bool = False) -> list[str]:
    low, high = (count, count) if isinstance(count, int) else count
    if not isinstance(value, list) or not low <= len(value) <= high:
        wanted = f"đúng {low}" if low == high else f"từ {low} đến {high}"
        raise invalid(f"{what[0].upper() + what[1:]} cần {wanted} dòng")
    return [_text(item, what, longest, empty=empty) for item in value]


def _choice(value, options: tuple[str, ...], what: str) -> str:
    if value not in options:
        raise invalid(f"{what[0].upper() + what[1:]} không có trong danh sách")
    return value


def check_episode(raw, kind: str, *, draft: bool = False) -> dict:
    """The episode as the template takes it, from what the page sent; an `invalid_sansale` error says what to fix. A
    key the template does not know is dropped, so what is stored is only what the render reads. A `draft` (what the page
    saves as it is typed) may hold empty texts and a deal price not under the reference price: `problems` lists them, so
    nothing is lost while typing and nothing empty is rendered."""
    if kind not in SANSALE_KINDS:
        raise invalid("Kiểu video này không có dữ liệu sansale")
    if not isinstance(raw, dict):
        raise invalid("Hãy nhập dữ liệu của tập")
    variants = raw.get("variants") if isinstance(raw.get("variants"), dict) else {}
    episode: dict = {
        "tap": raw.get("tap"),
        "theme": _choice(raw.get("theme"), THEMES, "bộ màu"),
        "variants": {name: _choice(variants.get(name), options, f"kiểu {name}") for name, options in VARIANTS.items()},
        "hook": _list(raw.get("hook"), "hook", 3, 40, empty=draft),
        "brand": _text(raw.get("brand"), "tên hiển thị", 60, empty=draft),
        "stamp": _text(raw.get("stamp"), "chữ trên tem", 20, empty=draft),
        "specs": _list(raw.get("specs"), "thông số", 3, 40, empty=draft),
        "oldPrice": _price(raw.get("oldPrice"), "giá tham khảo"),
        "dealPrice": _price(raw.get("dealPrice"), "giá deal"),
        "captions": _list(raw.get("captions"), "phụ đề", 4, 160, empty=draft),
    }
    tap = raw.get("tap")
    if kind == "sansale-buildpc":
        if isinstance(tap, bool) or not isinstance(tap, int) or not 1 <= tap <= 8:
            raise invalid("Số tập phải từ 1 đến 8")
        episode["tap"] = tap
        episode["slot"] = _choice(raw.get("slot"), SLOTS, "ô linh kiện")
        episode["art"] = _choice(raw.get("art", "main"), ARTS, "ảnh minh hoạ")
        episode["shortName"] = _text(raw.get("shortName"), "tên ngắn", 24, empty=draft)
        callout = raw.get("callout") if isinstance(raw.get("callout"), dict) else {}
        episode["callout"] = {
            "label": _text(callout.get("label"), "nhãn chỉ vào sản phẩm", 24, empty=draft),
            "sub": _text(callout.get("sub"), "dòng phụ của nhãn", 40, empty=draft),
        }
        episode["next"] = _text(raw.get("next"), "món của tập sau", 16, empty=draft)
        episode["poll"] = _list(raw.get("poll"), "lựa chọn bình chọn", 2, 16, empty=draft)
        if raw.get("dims") is not None:
            episode["dims"] = _list(raw.get("dims"), "kích thước", 2, 16, empty=draft)
        episode["owned"] = _owned(raw.get("owned"), draft)
        episode |= _point(raw.get("point"))  # on the main picture, in the product scene
        if (fit := _fit(raw.get("fit"))) is not None and fit["tags"]:
            episode["fit"] = fit
        if (intro := _intro(raw.get("intro"))) is not None:
            episode["intro"] = intro
        if raw.get("hook_mode") in ("money", "percent"):  # what the hook's accent line says (sansale_price.py)
            episode["hook_mode"] = raw["hook_mode"]
    else:
        # A review has no part of a series: what the template reads for one is fixed here, so every stored episode has the
        # template's own shape (`series`, `review.fit`, a top-level `cta`) and the samples are checked as they are.
        episode |= {"series": "review", "tap": 0, "slot": "", "owned": [], "next": "", "poll": ["", ""]}
        episode["art"] = _choice(raw.get("art", "none"), ARTS, "ảnh minh hoạ")
        short = raw.get("shortName")
        episode["shortName"] = _text(
            plain_brand(episode["brand"])[:24] if short is None else short, "tên ngắn", 24, empty=draft
        )
        callout = raw.get("callout")
        if not isinstance(callout, dict):  # the first two specs say what the callout would
            callout = {"label": episode["specs"][0][:24], "sub": episode["specs"][1][:40]}
        episode["callout"] = {
            "label": _text(callout.get("label"), "nhãn chỉ vào sản phẩm", 24, empty=draft),
            "sub": _text(callout.get("sub"), "dòng phụ của nhãn", 40, empty=draft),
        }
        if raw.get("dims") is not None:
            episode["dims"] = _list(raw.get("dims"), "kích thước", 2, 16, empty=draft)
        episode["review"] = _review(raw.get("review"), draft)
        episode["cta"] = _list(raw.get("cta"), "phần kết", 2, 40, empty=draft)
    # The scenes after the price: absent, the video is what it was before they existed (nothing is stored for them).
    # A review has them too; its "Hợp với ai" is the "Hợp với" box of the quick review, never a scene of its own.
    if features := _features(
        raw.get("features"), draft, REVIEW_FEATURES_MAX if kind == "sansale-review" else FEATURES_MAX
    ):
        episode["features"] = features
        if raw.get("feature_mode") is not None:
            episode["feature_mode"] = _choice(raw["feature_mode"], FEATURE_MODES, "kiểu ảnh tính năng")
        if variants.get("features") is not None:
            episode["variants"]["features"] = _choice(variants["features"], FEATURE_STYLES, "kiểu cảnh tính năng")
    fx = raw.get("fx")
    if isinstance(fx, dict):
        episode["fx"] = {"transition": _choice(fx.get("transition"), TRANSITIONS, "kiểu chuyển cảnh")} | {
            key: bool(fx.get(key)) for key in ("rays", "sparks", "flare", "chroma") if key in fx
        }
    if (voice := _voice(raw.get("voice"))) is not None:
        episode["voice"] = voice
    if episode["dealPrice"] >= episode["oldPrice"] and not draft:
        raise invalid("Giá deal phải thấp hơn giá tham khảo")
    if shop := clean_shop(raw.get("shop")):  # only words use it (sansale_shop.py): the render never reads it
        episode["shop"] = shop
    if link := clean_link(raw.get("buy_link")):  # only the pinned comment uses it (affiliate.comment_text)
        episode["buy_link"] = link
    if raw.get("say_shop") is True:  # the closing words name the shop only once a member says there is a booking
        episode["say_shop"] = True
    photo = raw.get("photo")  # a stock product's id (AffiliateProduct): its picture replaces the drawing in the video
    if isinstance(photo, int) and not isinstance(photo, bool) and photo > 0:
        episode["photo"] = photo
    episode |= _own_photo(raw)
    if raw.get("priced_at"):
        episode["priced_at"] = _moment(raw["priced_at"])
    return episode


VOICE_LINE_KEYS = (*sansale_intro.ALL_KEYS, "hook", "product", "price", "f1", "f2", "f3", "fit", "verdict", "outro")
VOICE_LINE_MAX = 400


def _own_photo(raw: dict) -> dict:
    """The episode's or a feature's own picture (`photo_media`, an id in `videos.sansale["photos"]`) and the words
    typed for "Tìm Google" (`photo_query`); nothing is stored for the ones not set."""
    found: dict = {}
    media = raw.get("photo_media")
    if media is not None:
        if isinstance(media, bool) or not isinstance(media, int) or media <= 0:
            raise invalid("Ảnh đã chọn không đúng")
        found["photo_media"] = media
    if query := _text(raw.get("photo_query"), "từ khoá tìm ảnh", PHOTO_QUERY_MAX, empty=True):
        found["photo_query"] = query
    return found


def is_line_key(key: str) -> bool:
    """A scene that can be read: a fixed one, a feature by its id ("f:f_8k2p"), or by its number as before ids."""
    return key in VOICE_LINE_KEYS or (key.startswith("f:") and bool(FEATURE_ID.match(key[2:])))


def _voice(raw) -> dict | None:
    """The narration of the episode (docs/decisions/2026-12-07-sansale-voice-music.md): `on` and, per scene, what is said when
    that differs from the caption (numbers and English names spelled as they are spoken). Nothing is stored for a video that is
    not read and has no line of its own, so it keeps the fingerprint of its last render."""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise invalid("Lời đọc phải có bật/tắt và các câu")
    lines = raw.get("lines") if isinstance(raw.get("lines"), dict) else {}
    unknown = [key for key in lines if not is_line_key(key)]
    if unknown:
        raise invalid(f"Câu lời đọc “{unknown[0]}” không có (hook, product, price, f1, f2, f3, fit, verdict, outro)")
    kept = {key: text for key in lines if (text := _text(lines.get(key), "lời đọc", VOICE_LINE_MAX, empty=True))}
    on = bool(raw.get("on"))
    return {"on": on, "lines": kept} if on or kept else None


def _intro(raw) -> dict | None:
    """The intro of episode 1 (docs/decisions/2026-12-08-sansale-intro.md): on or off, long or short, the small line at the
    top and each line's caption. An empty header or caption is a choice (nothing is drawn there); one that was never set
    takes its default. Nothing is stored for a video that has none, so it renders as before."""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise invalid("Intro phải có bật/tắt, kiểu và các câu")
    typed = raw.get("captions") if isinstance(raw.get("captions"), dict) else {}
    return {
        "on": bool(raw.get("on")),
        "variant": _choice(raw.get("variant", "long"), sansale_intro.VARIANTS, "kiểu intro"),
        "header": _text(
            raw.get("header", sansale_intro.HEADER), "dòng đầu của intro", sansale_intro.HEADER_MAX, empty=True
        ),
        "captions": {
            key: _text(typed.get(key, default), "phụ đề của intro", 160, empty=True)
            for key, default in sansale_intro.CAPTIONS.items()
        },
    }


def _owned(raw, draft: bool = False) -> list[dict]:
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > 7:
        raise invalid("Các món đã săn tối đa 7 món")
    return [
        {
            "slot": _choice(item.get("slot") if isinstance(item, dict) else None, SLOTS, "ô linh kiện"),
            "name": _text(item.get("name"), "tên món đã săn", 24, empty=draft),
            "price": _price(item.get("price"), "giá món đã săn"),
            "saved": max(0, int(item.get("saved") or 0)),
            "art": _choice(item.get("art", "main"), ARTS, "ảnh minh hoạ"),
        }
        for item in raw
    ]


def _review(raw, draft: bool = False) -> dict:
    if not isinstance(raw, dict):
        raise invalid("Hãy nhập phần đánh giá")
    score = raw.get("score")
    # No score yet is a draft state (null): `problems` reports it and the render refuses until it is typed.
    if score is not None and (
        isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 10 or (score * 2) % 1
    ):
        raise invalid("Điểm phải từ 0 đến 10, bước 0,5")
    found = {
        "pros": _list(raw.get("pros"), "ưu điểm", (1, 3), SPEC_MAX, empty=draft),
        "cons": _list(raw.get("cons"), "nhược điểm", (1, 2), SPEC_MAX, empty=draft),
        "fit": _list(raw.get("fit"), "nhãn hợp với", (2, 3), 20, empty=draft),
        "score": score,
    }
    levels = raw.get("conLevels")
    if levels is not None:  # one per con, "" for none; nothing is stored when none is set
        if not isinstance(levels, list) or len(levels) > len(found["cons"]):
            raise invalid("Mức độ nhược điểm phải khớp số nhược điểm")
        levels = [_choice(level, ("", *CON_LEVELS), "mức độ nhược điểm") for level in levels]
        if any(levels):
            found["conLevels"] = levels + [""] * (len(found["cons"]) - len(levels))
    not_fit = raw.get("notFit")
    if not_fit is not None:
        if not isinstance(not_fit, list) or len(not_fit) > NOT_FIT_MAX:
            raise invalid(f"Tối đa {NOT_FIT_MAX} nhãn không hợp với")
        labels = [_text(label, "nhãn không hợp với", 20, empty=True) for label in not_fit]
        if labels := [label for label in labels if label]:
            found["notFit"] = labels
    return found


def _words(text: str) -> int:
    return len(text.split())


def _feature_text(value, what: str, longest: int, words: int | None, draft: bool) -> str:
    text = _text(value, what, longest, empty=draft)
    if words is not None and _words(text) > words:
        raise invalid(f"{what[0].upper() + what[1:]} tối đa {words} từ")
    return text


def _unit(value, what: str = "Vùng nhấn") -> float:
    """A fraction of the picture, kept inside 0…1."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise invalid(f"{what} phải là số từ 0 đến 1")
    return min(1.0, max(0.0, float(value)))


def _focus(raw) -> dict | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise invalid("Vùng nhấn phải có x, y, w, h")
    box = {key: _unit(raw.get(key)) for key in ("x", "y", "w", "h")}
    box["w"], box["h"] = min(box["w"], 1 - box["x"]), min(box["h"], 1 - box["y"])
    if box["w"] <= 0 or box["h"] <= 0:
        raise invalid("Vùng nhấn không được rỗng")
    return box


def _point(raw) -> dict:
    """Where the pointer line ends on a scene's picture (`point`: x, y as fractions of it); nothing when not set."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise invalid("Điểm chỉ phải có x, y")
    return {"point": {key: round(_unit(raw.get(key), "Điểm chỉ"), 4) for key in ("x", "y")}}


def _source_and_star(item: dict) -> dict:
    """A feature's `source` and its `star` flag; nothing is stored for an empty source or an unticked star."""
    found: dict = {}
    if source := _text(item.get("source"), "nguồn ảnh", FEATURE_SOURCE_MAX, empty=True):
        found["source"] = source
    star = item.get("star")
    if star is not None and not isinstance(star, bool):
        raise invalid("Tính năng ăn tiền chỉ có bật hoặc tắt")
    if star:
        found["star"] = True
    return found


def _features(raw, draft: bool, limit: int = FEATURES_MAX) -> list[dict]:
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > limit:
        raise invalid(f"Tối đa {limit} tính năng")
    found = []
    for number, item in enumerate(raw, start=1):
        item = item if isinstance(item, dict) else {}
        key = item.get("id")
        if key is not None and (not isinstance(key, str) or not FEATURE_ID.match(key)):
            raise invalid(f"Tính năng {number}: mã tính năng không đúng")
        if key is not None and any(other.get("id") == key for other in found):
            raise invalid(f"Tính năng {number}: trùng mã với tính năng khác")
        try:
            found.append(
                {
                    "label": _text(item.get("label"), "chữ lớn của tính năng", FEATURE_LABEL_MAX, empty=draft).upper(),
                    "sub": _feature_text(item.get("sub"), "dòng phụ của tính năng", 40, FEATURE_SUB_WORDS, True),
                    "caption": _feature_text(item.get("caption"), "phụ đề của tính năng", 160, CAPTION_WORDS, True),
                    "focus": _focus(item.get("focus")),
                    "icon": _choice(item.get("icon", "none"), FEATURE_ICONS, "biểu tượng"),
                    **({"id": key} if key else {}),
                    **_own_photo(item),
                    **_point(item.get("point")),
                    **_source_and_star(item),
                }
            )
        except ApiError as err:  # say which one, so a tool that sent three knows where to look
            raise invalid(f"Tính năng {number}: {err.message[0].lower()}{err.message[1:]}") from None
    if sum(1 for item in found if item.get("star")) > STAR_FEATURES_MAX:
        raise invalid(f"Tối đa {STAR_FEATURES_MAX} tính năng ăn tiền")
    return found


def _fit(raw) -> dict | None:
    """The "Hợp với ai" scene; no tags, no scene (the page keeps the line the member typed in `note` and `caption`)."""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise invalid("Phần “Hợp với ai” phải có chip, lưu ý và phụ đề")
    tags = raw.get("tags") if isinstance(raw.get("tags"), list) else []
    tags = [_text(tag, "chip “hợp với”", FEATURE_LABEL_MAX, empty=True).upper() for tag in tags]
    tags = [tag for tag in tags if tag]
    if len(tags) > FIT_TAGS_MAX:
        raise invalid(f"Tối đa {FIT_TAGS_MAX} chip “hợp với”")
    return {
        "tags": tags,
        "note": _text(raw.get("note"), "lưu ý của cảnh “hợp với”", 40, empty=True),
        "caption": _feature_text(raw.get("caption"), "phụ đề của cảnh “hợp với”", 160, CAPTION_WORDS, True),
    }


def extra_frames(episode: dict) -> int:
    """How many frames the Tính năng and "Hợp với ai" scenes add to the 15 seconds (episodes.ts `extraFrames`)."""
    total = sum(
        FEATURE_LONG_FRAMES if item.get("star") or _words(item["caption"]) > 12 else FEATURE_FRAMES
        for item in episode.get("features", [])
    )
    fit = episode.get("fit")
    return total + (FIT_FRAMES if fit and fit["tags"] else 0)


BASE_FRAMES = 450  # the 15 seconds of hook, product, price and progress (the template's own length)


def seconds(episode: dict) -> float:
    """How long the video will be, the scenes after the price counted (the MP4 itself runs a tenth of a second longer)."""
    return round((sansale_intro.frames(episode) + BASE_FRAMES + extra_frames(episode)) / 30, 1)


def _moment(value) -> str:
    try:
        moment = datetime.fromisoformat(str(value))
    except ValueError:
        raise invalid("Thời điểm lấy giá không đọc được") from None
    return (moment if moment.tzinfo else moment.replace(tzinfo=UTC)).astimezone(UTC).isoformat()


# What the render reads, so a fix to a field the render ignores (the stamp time) never asks for a new render.
RENDER_FIELDS = (
    "series",
    "cta",
    "tap",
    "theme",
    "variants",
    "fx",
    "slot",
    "art",
    "hook",
    "brand",
    "shortName",
    "callout",
    "specs",
)
RENDER_FIELDS += (
    "photo_media",
    "feature_mode",
    "photo",
    "point",
    "dims",
    "oldPrice",
    "dealPrice",
    "stamp",
    "owned",
    "next",
    "poll",
    "captions",
    "features",
    "fit",
    "review",
    "voice",
    "intro",
)


def signature(episode: dict, kind: str, sound: dict | None = None) -> str:
    """The fingerprint of what changes the MP4: the render's fields and the kind. `render_signature` stores it when a
    render finishes; a different one now means "Dữ liệu đã đổi, chưa render lại". `sound` is what the video's own
    settings add (the voice, its speed, the chosen music: `sansale_voice.sound_state`); a video with none has the
    fingerprint it had before there was any sound to choose. A voice that is off leaves its lines out."""
    fields = {key: episode[key] for key in RENDER_FIELDS if key in episode}
    if not (episode.get("voice") or {}).get("on"):
        fields.pop("voice", None)
    _intro_as_rendered(episode, fields)
    _as_rendered(fields)
    parts: list = [kind, fields]
    if sound:
        parts.append(sound)
    plain = json.dumps(parts, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(plain.encode()).hexdigest()


def _intro_as_rendered(episode: dict, fields: dict) -> None:
    """Only the intro that is shown is in the fingerprint: its own length's captions and lines. One that is off, or left
    on a later episode, leaves nothing, so such a video has the fingerprint of one that never had an intro."""
    shown = sansale_intro.keys(episode)
    if not shown:
        fields.pop("intro", None)
    else:
        intro = fields["intro"]
        fields["intro"] = {**intro, "captions": {key: intro["captions"][key] for key in shown}}
    if voice := fields.get("voice"):
        hidden = set(sansale_intro.ALL_KEYS) - set(shown)
        fields["voice"] = {**voice, "lines": {k: v for k, v in (voice.get("lines") or {}).items() if k not in hidden}}


def _as_rendered(fields: dict) -> None:
    """What is only the app's bookkeeping leaves the fingerprint: a feature's id and search words, "legacy", and the id
    in a voice line's key (read by position, as the video shows it). So an episode made before these keeps the
    fingerprint of its last render."""
    if fields.get("feature_mode") == "legacy":
        del fields["feature_mode"]
    features = fields.get("features")
    if not features:
        return
    position = {f"f:{item['id']}": f"f{number}" for number, item in enumerate(features, 1) if item.get("id")}
    fields["features"] = [
        {k: v for k, v in item.items() if k not in ("id", "photo_query", "source")} for item in features
    ]
    if voice := fields.get("voice"):
        lines = {position.get(key, key): text for key, text in (voice.get("lines") or {}).items()}
        fields["voice"] = {**voice, "lines": lines}


def new_feature_id() -> str:
    return f"f_{secrets.token_hex(3)}"


def identified(features: list, before: list) -> list:
    """The features with their ids: one sent without takes the id of the feature before it that it matches (same words,
    then the same big word, then the same place), so its voice stays with it; else a new one."""
    result = [dict(item) if isinstance(item, dict) else item for item in features]
    taken = {item.get("id") for item in result if isinstance(item, dict)}

    def label(item) -> str:
        return str(item.get("label") or "").strip().upper()

    tests = (
        lambda new, old, i, j: label(new) == label(old) and new.get("caption") == old.get("caption"),
        lambda new, old, i, j: bool(label(new)) and label(new) == label(old),
        lambda new, old, i, j: i == j,
    )
    for same in tests:
        for i, item in enumerate(result):
            if not isinstance(item, dict) or item.get("id"):
                continue
            for j, old in enumerate(before):
                key = old.get("id")
                if key and key not in taken and same(item, old, i, j):
                    item["id"] = key
                    taken.add(key)
                    break
    for item in result:
        if isinstance(item, dict) and not item.get("id"):
            item["id"] = new_feature_id()
    return result


def keyed_patch(before: dict, patch: dict) -> dict:
    """A change as it is merged: its features have ids, and a voice line named by number (f1) is the line of the feature
    that has that place after the change."""
    patch = dict(patch)
    features = before.get("features") or []
    if isinstance(patch.get("features"), list):
        features = patch["features"] = identified(patch["features"], features)
    voice = patch.get("voice")
    if isinstance(voice, dict) and isinstance(voice.get("lines"), dict):
        keys = {
            f"f{n}": f"f:{item['id']}"
            for n, item in enumerate(features, 1)
            if isinstance(item, dict) and item.get("id")
        }
        patch["voice"] = {**voice, "lines": {keys.get(key, key): text for key, text in voice["lines"].items()}}
    return patch


def _keep_points(episode: dict, before: dict) -> None:
    """A point belongs to the picture it was put on: it goes when the scene has no picture, or when the picture changed
    and the point is still the old one. Edits `episode` (its features are already copies, `identified`)."""

    def stale(item: dict, old: dict, pictures: tuple[str, ...]) -> bool:
        if all(item.get(key) is None for key in pictures):
            return True
        changed = any(item.get(key) != old.get(key) for key in pictures)
        return bool(old) and changed and item.get("point") == old.get("point")

    if "point" in episode and stale(episode, before, ("photo_media", "photo")):
        del episode["point"]
    previous = {item.get("id"): item for item in before.get("features") or [] if item.get("id")}
    for item in episode.get("features") or []:
        if "point" in item and stale(item, previous.get(item.get("id")) or {}, ("photo_media",)):
            del item["point"]


def settle(episode: dict, before: dict | None = None) -> dict:
    """A checked episode ready to keep (`before`: what was stored, None for a new one): every feature has an id, the
    voice lines follow the ids and those of a removed feature go, and the features' kind of picture is set. A new set of
    features is "own_photo"; one made before stays "legacy" until a feature gets a picture or the page asks."""
    episode = dict(episode)
    old = (before or {}).get("features") or []
    features = episode.get("features")
    if features:
        features = episode["features"] = identified(features, old)
        if any(item.get("photo_media") for item in features) or episode.get("feature_mode") == "own_photo":
            episode["feature_mode"] = "own_photo"
        else:
            episode["feature_mode"] = episode.get("feature_mode") or ("legacy" if old else "own_photo")
    else:
        episode.pop("feature_mode", None)
    _keep_points(episode, before or {})
    if voice := episode.get("voice"):
        keys = {f"f{n}": f"f:{item['id']}" for n, item in enumerate(features or [], 1)}
        live = set(keys.values())
        lines = {keys.get(key, key): text for key, text in voice["lines"].items()}
        lines = {key: text for key, text in lines.items() if not key.startswith("f:") or key in live}
        if voice["on"] or lines:
            episode["voice"] = {**voice, "lines": lines}
        else:
            del episode["voice"]
    return episode


def is_outdated(episode: dict, kind: str, rendered: str | None, sound: dict | None = None) -> bool:
    """The data changed after the last render (or there is no render yet)."""
    return rendered != signature(episode, kind, sound)


_STARRED = re.compile(r"\*([^*]*)\*")


def plain_brand(brand: str) -> str:
    """The brand without its `*…*` colour marks, for a title or a name."""
    return _STARRED.sub(r"\1", brand)


def _filled(value) -> bool:
    """No text anywhere in the episode is empty."""
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, list):
        return all(_filled(item) for item in value)
    if isinstance(value, dict):
        return all(_filled(item) for item in value.values())
    return True


def problems(
    episode: dict,
    kind: str,
    *,
    now: datetime,
    rendered: str | None,
    post_title: str,
    has_affiliate: bool,
    sound: dict | None = None,
    voice: dict | None = None,
    has_photo: bool = True,
    length: float | None = None,
    intro_seconds: float | None = None,
    product_seconds: float | None = None,
) -> list[dict]:
    """What is not right yet, one dict per item: `id` (a stable name), `field` (the id of the input to fix, so the page
    can focus it) and `message` (what is wrong, in words). The page shows the box only when this is not empty."""
    found: list[dict] = []

    def add(id_: str, field: str, message: str) -> None:
        found.append({"id": id_, "field": field, "message": message})

    priced = episode.get("priced_at")
    if priced and now - datetime.fromisoformat(priced) > PRICE_MAX_AGE:
        add("price_old", "sansale-price", "Giá tham khảo và giá deal đã quá 24 giờ, hãy kiểm tra lại trên sàn.")
    if rendered is not None and is_outdated(episode, kind, rendered, sound):
        add("outdated", "render", "Dữ liệu đã đổi, chưa render lại.")
    for number, line in enumerate(episode["hook"], start=1):
        if len(line) > HOOK_LINE_MAX:
            add(
                "hook_long",
                f"sansale-hook-{number}",
                f"Dòng hook {number} dài {len(line)} ký tự, nên ≤ {HOOK_LINE_MAX}.",
            )
    texts = [("sansale-spec", "Thông số", episode["specs"])]
    if kind == "sansale-review":
        texts += [
            ("sansale-pro", "Ưu điểm", episode["review"]["pros"]),
            ("sansale-con", "Nhược điểm", episode["review"]["cons"]),
        ]
    for field, name, items in texts:
        for number, item in enumerate(items, start=1):
            if len(item) > SPEC_MAX:
                add("spec_long", f"{field}-{number}", f"{name} {number} dài {len(item)} ký tự, nên ≤ {SPEC_MAX}.")
    if episode["dealPrice"] >= episode["oldPrice"]:
        add("price_order", "sansale-price", "Giá deal phải thấp hơn giá tham khảo.")
    elif kind == "sansale-buildpc":
        from . import sansale_price  # imported here: it needs this module

        for field in sansale_price.stale(episode):
            add("figure_stale", field, "Còn nhắc một con số không khớp với hai giá hiện tại, hãy kiểm tra lại.")
    # A review's part fields (slot, next, poll) are empty on purpose.
    # The sub line, the caption and the icon of a feature, and the note and caption of "Hợp với ai", may be empty.
    skipped = ("slot", "next", "poll") if kind == "sansale-review" else ()
    checked = {k: v for k, v in episode.items() if k not in skipped + ("features", "fit", "intro")}
    checked["features"] = [item["label"] for item in episode.get("features", [])]
    if not _filled(checked):
        add("empty", "sansale-brand", "Còn ô trống trong dữ liệu tập, hãy điền đủ trước khi render.")
    if kind == "sansale-review":
        seconds_now = seconds(episode) if length is None else length
        if seconds_now < REVIEW_MIN_SECONDS:
            add(
                "review_short",
                "sansale-features",
                f"Video dài {seconds_now:g} giây, ngắn hơn {REVIEW_MIN_SECONDS} giây: thêm một tính năng.",
            )
        elif seconds_now > REVIEW_MAX_SECONDS:
            add(
                "review_long",
                "sansale-features",
                f"Video dài {seconds_now:g} giây, dài hơn {REVIEW_MAX_SECONDS} giây: bớt một cảnh hoặc rút lời đọc.",
            )
    elif extra_frames(episode) > EXTRA_MAX_FRAMES:
        add(
            "extras_long",
            "sansale-features",
            "Các cảnh tính năng và “hợp với” dài quá 14 giây, nên bớt một cảnh hoặc rút phụ đề.",
        )
    shown = sansale_intro.keys(episode)
    if shown == sansale_intro.KEYS["short"] and (intro_seconds or 0) > sansale_intro.SHORT_MAX_SECONDS:
        add(
            "intro_long",
            f"sansale-voice-{shown[0]}",
            f"Intro ngắn dài {intro_seconds:g} giây, nên tối đa {sansale_intro.SHORT_MAX_SECONDS} giây: rút lời đọc.",
        )
    if kind == "sansale-review" and episode["review"].get("score") is None:
        add("no_score", "sansale-score", "Chưa có điểm.")
    if kind == "sansale-review":
        found += sansale_review_checks.reminders(episode)
        found += sansale_review_checks.blockers(episode, seconds(episode) if length is None else length)
        if (product_seconds or 0) > sansale_review_checks.PRODUCT_VOICE_MAX_SECONDS:
            add(
                "product_voice_long",
                "sansale-voice-product",
                f"Lời đọc cảnh Sản phẩm dài {product_seconds:g} giây, nên ≤ "
                f"{sansale_review_checks.PRODUCT_VOICE_MAX_SECONDS}: chuyển thông số sang mục Tính năng.",
            )
    if voice:
        if voice["missing"]:
            add(
                "voice_missing",
                "sansale-voice",
                f"Còn {voice['missing']} câu chưa có giọng đọc: render sẽ tạo (tốn ký tự), hoặc bấm “Tạo giọng đọc” để nghe thử trước.",
            )
        if voice["fallback"]:
            add(
                "voice_fallback",
                "sansale-voice",
                f"Giọng đã chọn lỗi hoặc hết ký tự, đã dùng giọng phụ cho: {', '.join(voice['fallback'])}.",
            )
    if not post_title.strip():
        add("no_title", "sansale-post-title", "Chưa có tiêu đề khi đăng.")
    if not has_photo:
        add("no_photo", "sansale-photo", "Sản phẩm chưa có ảnh: thêm ảnh cho sản phẩm hoặc dán ảnh vào cảnh Sản phẩm.")
    if not has_affiliate:
        add("no_affiliate", "sansale-affiliate", "Chưa gắn link affiliate.")
    return found


# The problems that stop a render (the others only warn): a render never takes empty or impossible data.
BLOCKING = (
    "empty",
    "price_order",
    "hook_long",
    "spec_long",
    "no_score",
    "review_no_feature",
    "feature_no_photo",
    "review_few_pros",
    "review_no_con",
    "review_over",
)


def blocking(episode: dict, kind: str) -> list[dict]:
    """The problems of the episode itself that a render must not start with."""
    found = problems(episode, kind, now=datetime.now(UTC), rendered=None, post_title="x", has_affiliate=True)
    return [item for item in found if item["id"] in BLOCKING]


def merged(old: dict, patch: dict) -> dict:
    """The episode with a partial change put in: a key of the patch replaces the old one, except the objects the page
    edits one field at a time (`variants`, `callout`, `review`, `fx`), which keep the fields the patch leaves out."""
    new = dict(old)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(old.get(key), dict):
            new[key] = {**old[key], **value}
        else:
            new[key] = value
    # The intro's captions change one at a time.
    if isinstance(patch.get("intro"), dict) and isinstance(patch["intro"].get("captions"), dict):
        captions = (old.get("intro") or {}).get("captions") or {}
        new["intro"]["captions"] = {**captions, **patch["intro"]["captions"]}
    # The lines of the voice change one at a time too (an empty one goes back to the caption).
    if isinstance(patch.get("voice"), dict) and isinstance(patch["voice"].get("lines"), dict):
        new["voice"]["lines"] = {**((old.get("voice") or {}).get("lines") or {}), **patch["voice"]["lines"]}
    return new


# The template's ten ready-made looks ("Mẫu 01…10", TEMPLATES in remotion/sansale/src/episodes.ts): the colour set, the
# four styles and the transition. test_sansale.py checks this list against the template's own export.
LOOKS: tuple[tuple[str, dict, str], ...] = (
    ("doNeon", {"hook": "slam", "product": "tilt", "price": "slot", "outro": "teaser"}, "glitch"),
    ("cyberTim", {"hook": "slide", "product": "specs", "price": "bars", "outro": "poll"}, "iris"),
    ("hoPhach", {"hook": "scramble", "product": "orbit", "price": "tag", "outro": "teaser"}, "stripes"),
    ("bangLanh", {"hook": "depth", "product": "blueprint", "price": "slot", "outro": "poll"}, "blinds"),
    ("synthwave", {"hook": "slam", "product": "orbit", "price": "bars", "outro": "teaser"}, "stripes"),
    ("matrix", {"hook": "scramble", "product": "blueprint", "price": "slot", "outro": "poll"}, "glitch"),
    ("vangDen", {"hook": "depth", "product": "tilt", "price": "tag", "outro": "teaser"}, "iris"),
    ("hoangHon", {"hook": "slide", "product": "orbit", "price": "slot", "outro": "poll"}, "blinds"),
    ("aurora", {"hook": "scramble", "product": "specs", "price": "tag", "outro": "teaser"}, "iris"),
    ("tokyo", {"hook": "depth", "product": "blueprint", "price": "bars", "outro": "poll"}, "stripes"),
)


def look(number: int) -> tuple[str, dict, str]:
    """Mẫu `number` (1…10) as (theme, variants, transition)."""
    if not 1 <= number <= len(LOOKS):
        raise invalid("Mẫu không có trong danh sách")
    return LOOKS[number - 1]


def pick_look(previous: dict | None, start: int) -> int:
    """A look that differs from the episode before it ("Tự chọn, khác tập trước"): the first, from number `start` on
    (wrapping), whose colour set is not the previous episode's and whose styles are not all the same. With no previous
    episode, `start` itself."""
    for step in range(len(LOOKS)):
        number = (start - 1 + step) % len(LOOKS) + 1
        theme, variants, _ = LOOKS[number - 1]
        if previous is None or (theme != previous.get("theme") and variants != previous.get("variants")):
            return number
    return start


def same_look(previous: dict) -> tuple[str, dict, str]:
    """The look of the episode before, as it is stored (colour set, the four styles, the transition): a whole PC keeps
    one look unless the member asks for another."""
    variants = {name: previous["variants"][name] for name in VARIANTS}
    transition = (previous.get("fx") or {}).get("transition")
    return previous["theme"], variants, transition if transition in TRANSITIONS else LOOKS[0][2]


def pick_review_look(previous: dict | None) -> int:
    """The look of a new review video: with no review before, aurora (9); otherwise the first from aurora on whose colour
    set and whose styles (the outro apart: a review always ends on its own "cta") differ from the previous review's."""
    start = 9
    if previous is None:
        return start

    def styles(variants: dict | None) -> dict:
        return {k: v for k, v in (variants or {}).items() if k != "outro"}

    for step in range(len(LOOKS)):
        number = (start - 1 + step) % len(LOOKS) + 1
        theme, variants, _ = LOOKS[number - 1]
        if theme != previous.get("theme") and styles(variants) != styles(previous.get("variants")):
            return number
    return start
