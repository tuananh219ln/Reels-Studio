"""The shop a Review đơn video says it was hunted at (docs/decisions/2026-12-08-sansale-shop-voice.md). The shop's name is
`episode["shop"]`, from the product's `shop_name` and editable on the page. It only reaches words, and only while the member
ticked "Nói tên shop" (`episode["say_shop"]`: a shop is named once there is a booking with it): the closing scene's caption
and spoken line start from a sentence with the shop and the deal price said as the channel says it ("một củ ba mốt").
The platform is never named, since the video is posted on TikTok as well. A line the member wrote themselves is never
replaced: only one still equal to the sentence made from the old shop and price follows a change."""

from .buildpc import SPOKEN_DIGITS, spoken_price
from .sansale import clean_shop as clean

NO_SHOP_CAPTION = "Link mua ở bình luận ghim nhé!"


def deal_words(value: int) -> str:
    """A deal price as the channel says it: 1_310_000 -> "một củ ba mốt", 2_900_000 -> "hai củ chín", 650_000 ->
    "sáu trăm năm mươi nghìn". A price with no short way to say it falls back to `spoken_price`."""
    millions, rest = divmod(value, 1_000_000)
    if millions:
        if millions >= 10 or rest % 10_000:
            return spoken_price(value)
        word = f"{SPOKEN_DIGITS[millions]} củ"
        if not rest:
            return word
        hundreds, tens = rest // 100_000, rest // 10_000 % 10
        tail = SPOKEN_DIGITS[hundreds]
        if tens:
            tail += " " + {1: "mốt", 5: "lăm"}.get(tens, SPOKEN_DIGITS[tens])
        return f"{word} {tail}"
    if value % 1000 or not value:
        return spoken_price(value)
    thousands = value // 1000
    hundreds, tens, units = thousands // 100, thousands // 10 % 10, thousands % 10
    words = [f"{SPOKEN_DIGITS[hundreds]} trăm"] if hundreds else []
    if tens == 1:
        words.append("mười")
    elif tens:
        words.append(f"{SPOKEN_DIGITS[tens]} mươi")
    elif units and hundreds:
        words.append("lẻ")
    if units:
        words.append("lăm" if units == 5 and tens else "mốt" if units == 1 and tens > 1 else SPOKEN_DIGITS[units])
    return " ".join([*words, "nghìn"])


def closing(kind: str, shop: object, short_name: str, deal: int) -> tuple[str, str] | None:
    """The caption and the spoken line the closing scene of a Review starts with ("" for no spoken line: the caption
    is read); None for a video that is not a Review."""
    if kind != "sansale-review":
        return None
    shop = clean(shop)
    if not shop:
        return NO_SHOP_CAPTION, ""
    caption = f"Giá này săn ở shop {shop}, link ở bình luận ghim!"
    spoken = (
        f"{short_name} này mình săn được {deal_words(deal)} ở shop {shop}, link mình để ở bình luận ghim nhé anh em."
    )
    return caption, spoken


def named_shop(episode: dict) -> str:
    """The shop the episode's words name: its shop when "Nói tên shop" is ticked, else none."""
    return clean(episode.get("shop")) if episode.get("say_shop") else ""


def _state(episode: dict) -> tuple:
    return named_shop(episode), episode.get("dealPrice"), episode.get("shortName")


def follow(before: dict, episode: dict, kind: str) -> dict:
    """`episode` (checked, the member's change in) with the closing scene's default words made again when the shop, the deal
    price or the short name changed, and only where the words were still the old default or empty."""
    old = closing(kind, *(_state(before)[0], _state(before)[2] or "", _state(before)[1] or 0))
    if old is None or _state(before) == _state(episode):
        return episode
    shop, deal, short = _state(episode)
    caption, spoken = closing(kind, shop, short or "", deal or 0)
    captions = list(episode["captions"])
    if captions[3] in (old[0], ""):
        captions[3] = caption
    voice = episode.get("voice") or {"on": False, "lines": {}}
    lines = dict(voice.get("lines") or {})
    if lines.get("outro", "") in (old[1], ""):
        if spoken:
            lines["outro"] = spoken
        else:
            lines.pop("outro", None)
    made = {**episode, "captions": captions}
    if voice.get("on") or lines:
        made["voice"] = {"on": bool(voice.get("on")), "lines": lines}
    else:
        made.pop("voice", None)
    return made
