"""The "Intro" before the hook of episode 1 of a Build PC set (docs/decisions/2026-12-08-sansale-intro.md): what it
says by default, which lines each length has and how long they last. It names no marketplace: the video is posted on
Facebook and TikTok. Data and arithmetic only; `sansale.py` checks what a member sends."""

VARIANTS = ("long", "short")  # about 10 seconds in three beats, or one beat of 3 to 5 seconds
HEADER = "SERIES MỚI · KÊNH PC"
HEADER_MAX = 28
KEYS = {"long": ("intro1", "intro2", "intro3"), "short": ("intro",)}
ALL_KEYS = KEYS["long"] + KEYS["short"]
LABELS = {"intro1": "Intro 1", "intro2": "Intro 2", "intro3": "Intro 3", "intro": "Intro"}
# What a beat lasts without a voice (frames at 30 fps; episodes.ts holds the same numbers).
FRAMES = {"intro1": 90, "intro2": 96, "intro3": 108, "intro": 90}
SHORT_MAX_SECONDS = 5

CAPTIONS = {
    "intro1": "Dạo này đang có một kiểu build PC khá hot anh em ạ.",
    "intro2": "Thay vì bỏ một cục tiền mua nguyên bộ, mình săn sale từng món, góp dần rồi tự ráp.",
    "intro3": "8 món, 8 tập, xem cuối cùng tiết kiệm được bao nhiêu nhé!",
    "intro": "Săn sale từng món, build PC giá rẻ, 8 món 8 tập!",
}
# What is said where it differs from the caption: no English word, numbers spelled out.
SPOKEN = {
    "intro1": "Dạo này đang có một kiểu ráp máy khá hot anh em ạ.",
    "intro3": "Tám món, tám tập, xem cuối cùng tiết kiệm được bao nhiêu nhé!",
    "intro": "Săn sale từng món, ráp máy giá rẻ, tám món tám tập!",
}


def new(variant: str) -> dict:
    """The intro a new episode 1 starts with. Both lengths' captions are kept, so the member can switch."""
    return {"on": True, "variant": variant, "header": HEADER, "captions": dict(CAPTIONS)}


def keys(episode: dict) -> tuple[str, ...]:
    """The lines of the intro the video shows, in order; none for a review, an episode after the first, an intro turned
    off, or a video made before there were intros."""
    intro = episode.get("intro")
    if not intro or not intro.get("on") or episode.get("tap") != 1 or episode.get("series") == "review":
        return ()
    return KEYS[intro["variant"]]


def frames(episode: dict) -> int:
    """How long the intro lasts without a voice."""
    return sum(FRAMES[key] for key in keys(episode))
