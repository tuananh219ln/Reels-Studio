"""A Săn Sale video as its page lists it: the scenes in the video's order with when each plays, and what needs a look,
each on the scene it belongs to (docs/decisions/2026-12-07-sansale-scene-page.md)."""

from sqlalchemy.orm import object_session

from . import sansale_photos, sansale_voice
from .models import AffiliateProduct, Video

GENERAL, HEADER = "general", "header"  # not a scene: the "Chung" card and the page's top bar
_SCENE_OF = {
    "price_old": "price",
    "price_order": "price",
    "hook_long": "hook",
    "spec_long": "product",
    "product_voice_long": "product",
    "no_photo": "product",
    "outdated": HEADER,
    "intro_long": "intro",
}


def scenes(video: Video, episode: dict) -> list[dict]:
    """Every scene: `key` (the voice line's), `from` and `seconds` in seconds, as long as the voices made so far."""
    plan = sansale_voice.timeline(episode, sansale_voice.spoken_seconds(video, episode))
    parts = [(item["key"], item["frames"]) for item in plan["intro"]]
    parts += [("hook", plan["hook"]), ("product", plan["product"]), ("price", plan["price"])]
    for extra in plan["extras"]:
        key = "fit" if extra["kind"] == "fit" else sansale_voice.feature_key(episode, extra["index"])
        parts.append((key, extra["frames"]))
    if "verdict" in plan:
        parts.append(("verdict", plan["verdict"]))
    parts.append(("outro", plan["outro"]))
    found, at = [], 0
    for key, frames in parts:
        found.append(
            {"key": key, "from": round(at / sansale_voice.FPS, 2), "seconds": round(frames / sansale_voice.FPS, 2)}
        )
        at += frames
    return found


def _shop_picture_may_name_another(video: Video, episode: dict) -> bool:
    """The main picture is the shop's, and its link sells several variants."""
    session = object_session(video)
    if session is None or not episode.get("photo") or episode.get("photo_media"):
        return False
    product = session.get(AffiliateProduct, episode["photo"])
    return bool(product and (product.specs or {}).get("variants_ambiguous"))


def issues(video: Video, episode: dict, problems: list[dict]) -> list[dict]:
    """`problems` (sansale.problems) each with its `scene`, the missing voices said scene by scene, and what the
    pictures warn about."""
    found = []
    for problem in problems:
        if problem["id"] == "voice_missing":
            continue  # said per scene below
        scene = _SCENE_OF.get(problem["id"], "product" if problem["id"].startswith("compat_") else GENERAL)
        if problem["id"] == "feature_no_photo":
            scene = sansale_voice.feature_key(episode, int(problem["field"].split("-")[2]) - 1)
        found.append({**problem, "scene": scene})

    def add(id_: str, scene: str, field: str, message: str) -> None:
        found.append({"id": id_, "scene": scene, "field": field, "message": message})

    if sansale_voice.voice_on(episode):
        for line in sansale_voice.lines_to_make(video, episode):
            add("voice_missing", line["key"], "sansale-make-voice", f"{line['label']}: chưa tạo giọng.")
    photos = sansale_photos.of(video.sansale)
    named = [("product", "Sản phẩm", episode.get("photo_media"))]
    for index, item in enumerate(episode.get("features") or []):
        key = sansale_voice.feature_key(episode, index)
        named.append((key, f"Tính năng {index + 1}", item.get("photo_media")))
    for scene, label, media in named:
        for warning in (photos.get(str(media)) or {}).get("warnings", []):
            add("photo", scene, "sansale-photo", f"{label}: {warning[0].lower()}{warning[1:]}.")
    if _shop_picture_may_name_another(video, episode):
        add("shop_photo", "product", "sansale-photo", "Sản phẩm: ảnh shop có thể ghi tên phân loại khác.")
    return found
