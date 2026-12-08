"""The reminders on a "Săn Sale Review đơn" episode that only warn (docs/decisions/2026-12-08-review-reminders.md): a hook
that is too long or names the product's model, a pro that only repeats a spec, a caption that says a price other than
the one in the price box, and a "hợp với" label for everyone. They go with the other problems of `sansale.problems`."""

import re

HOOK_WORDS_MAX = 12
PRODUCT_VOICE_MAX_SECONDS = 6  # the product scene names the product and says one line about it
EVERYONE = ("mọi người", "tất cả", "ai cũng")
ROUNDING = ("gần", "khoảng", "tầm", "hơn", "trên", "dưới", "xấp xỉ")  # a word before a rounded price says it is rounded
_MILLIONS = re.compile(r"(?:(?P<word>\w+)\s+)?(?P<n>\d+(?:[.,]\d+)?)\s*triệu", re.IGNORECASE)
_DIGITS = re.compile(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+)\s*đ?", re.IGNORECASE)


def _model(brand: str) -> str:
    """The model the brand marks with stars (`AULA *AU75*`), or ''."""
    found = re.search(r"\*([^*]+)\*", brand)
    return found.group(1).strip().lower() if found else ""


def _said_price(text: str, prices: set[int]) -> bool:
    """Whether the text says a price other than `prices`: "1,4 triệu" for 1.399.000đ (unless "gần 1,4 triệu") or a
    full figure that is none of them."""
    for found in _MILLIONS.finditer(text):
        if (found["word"] or "").lower() in ROUNDING:
            continue
        value = round(float(found["n"].replace(",", ".")) * 1_000_000)
        if value not in prices:
            return True
    return any(int(found[1].replace(".", "")) not in prices for found in _DIGITS.finditer(text))


def reminders(episode: dict) -> list[dict]:
    """`id`, `field` and `message` of each reminder, in the shape of `sansale.problems`."""
    found: list[dict] = []

    def add(id_: str, field: str, message: str) -> None:
        found.append({"id": id_, "field": field, "message": message})

    hook = " ".join(episode.get("hook") or [])
    model = _model(episode.get("brand", ""))
    if len(hook.split()) > HOOK_WORDS_MAX:
        add("hook_words", "sansale-hook-1", f"Hook dài {len(hook.split())} từ, nên ≤ {HOOK_WORDS_MAX}.")
    if model and model in hook.lower():
        add("hook_model", "sansale-hook-1", "Hook đã nêu mã sản phẩm: để dành cho cảnh Sản phẩm.")

    review = episode.get("review") or {}
    known = {
        item.strip().lower()
        for item in [*(episode.get("specs") or []), *(f["label"] for f in episode.get("features") or [])]
        if item
    }
    for number, pro in enumerate(review.get("pros") or [], start=1):
        if pro.strip().lower() in known:
            add("pro_repeats_spec", f"sansale-pro-{number}", f"Ưu điểm {number} chép lại một thông số: nói lợi ích.")
    for label in review.get("fit") or []:
        if any(word in label.lower() for word in EVERYONE):
            add("fit_everyone", "sansale-fit", f"“{label}” quá chung: hãy nêu nhóm người dùng cụ thể.")

    for number, item in enumerate(episode.get("features") or [], start=1):
        if item.get("photo_media") and not item.get("source"):
            add("feature_no_source", f"sansale-feature-{number}-source", f"Tính năng {number}: ảnh chưa ghi nguồn.")

    prices = {episode["oldPrice"], episode["dealPrice"], episode["oldPrice"] - episode["dealPrice"]}
    for number, caption in enumerate(episode.get("captions") or [], start=1):
        if _said_price(caption, prices):
            add(
                "price_caption",
                f"sansale-caption-{number}",
                f"Phụ đề {number} nêu giá khác số trong ô giá: ghi đúng số hoặc thêm “gần”.",
            )
    return found
