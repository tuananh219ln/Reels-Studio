"""The intro before the hook of episode 1 of a Build PC set (docs/decisions/2026-12-08-sansale-intro.md): what is kept,
which videos show it, how long it lasts and what it says, with no database."""

from datetime import UTC, datetime
from types import SimpleNamespace

from test_sansale import BUILD, REVIEW

from reels_api import sansale, sansale_intro, sansale_voice
from reels_api.sansale_render import props_of

FIRST = {**BUILD, "tap": 1}


def kept(variant="long", **intro) -> dict:
    raw = {**FIRST, "intro": {"on": True, "variant": variant, **intro}}
    return sansale.check_episode(raw, "sansale-buildpc")


def test_an_intro_takes_the_series_header_and_captions_and_names_no_marketplace():
    intro = kept()["intro"]
    assert intro["header"] == "SERIES MỚI · KÊNH PC"
    assert intro["captions"] == sansale_intro.CAPTIONS
    said = " ".join([*sansale_intro.CAPTIONS.values(), *sansale_intro.SPOKEN.values(), sansale_intro.HEADER])
    for name in ("shopee", "lazada", "tiktok", "tiki"):
        assert name not in said.lower()


def test_only_an_intro_that_is_on_in_episode_1_of_a_build_is_shown():
    assert sansale_intro.keys(kept()) == ("intro1", "intro2", "intro3")
    assert sansale_intro.keys(kept("short")) == ("intro",)
    assert sansale_intro.keys(kept(on=False)) == ()
    assert sansale_intro.keys({**kept(), "tap": 2}) == ()  # data left on a later episode
    assert sansale_intro.keys(sansale.check_episode(FIRST, "sansale-buildpc")) == ()  # made before intros
    review = sansale.check_episode({**REVIEW, "intro": {"on": True}}, "sansale-review")
    assert "intro" not in review


def test_the_intro_is_read_first_and_the_length_counts_its_beats():
    episode = {**kept(), "voice": {"on": True, "lines": dict(sansale_intro.SPOKEN)}}
    lines = sansale_voice.lines_of(episode)
    assert [line["key"] for line in lines[:4]] == ["intro1", "intro2", "intro3", "hook"]
    assert (
        lines[0]["text"] == sansale_intro.SPOKEN["intro1"] and lines[0]["caption"] == sansale_intro.CAPTIONS["intro1"]
    )
    assert lines[1]["text"] == lines[1]["caption"]
    plain = sansale.check_episode(FIRST, "sansale-buildpc")
    assert sansale.seconds(kept()) == round(sansale.seconds(plain) + (90 + 96 + 108) / 30, 1)
    assert sansale.seconds(kept("short")) == round(sansale.seconds(plain) + 3, 1)
    plan = sansale_voice.timeline(episode, {"intro1": 4.0})
    assert [item["frames"] for item in plan["intro"]] == [132, 96, 108]  # the voice and 0,4 s
    starts = sansale_voice._starts(episode, plan)
    assert (starts["intro1"], starts["intro2"], starts["intro3"], starts["hook"]) == (0, 132, 228, 336)


def test_an_intro_that_is_not_shown_leaves_the_video_as_it_was():
    plain = sansale.check_episode(FIRST, "sansale-buildpc")
    before = sansale.signature(plain, "sansale-buildpc")
    assert sansale.signature(kept(on=False), "sansale-buildpc") == before
    assert sansale.signature(kept(), "sansale-buildpc") != before
    # A change to the other length's caption asks for no new render.
    other = kept(captions={"intro": "Câu khác"})
    assert sansale.signature(other, "sansale-buildpc") == sansale.signature(kept(), "sansale-buildpc")
    video = SimpleNamespace(id=1, sansale={"episode": kept(on=False)})
    assert "intro" not in props_of(video, None)["ep"]
    video.sansale = {"episode": kept()}
    assert props_of(video, None)["ep"]["intro"]["variant"] == "long"


def test_an_empty_header_is_allowed_and_a_short_intro_over_5_seconds_only_warns():
    assert not sansale.blocking(kept(header=""), "sansale-buildpc")

    def ids(episode, seconds):
        found = sansale.problems(
            episode,
            "sansale-buildpc",
            now=datetime.now(UTC),
            rendered=None,
            post_title="t",
            has_affiliate=True,
            intro_seconds=seconds,
        )
        return {item["id"] for item in found}

    assert "intro_long" in ids(kept("short"), 5.4)
    assert "intro_long" not in ids(kept("short"), 5.0)
    assert "intro_long" not in ids(kept(), 10.4)


def test_one_caption_changes_at_a_time():
    changed = sansale.merged(kept(), {"intro": {"captions": {"intro2": "Mới"}}})
    assert changed["intro"]["captions"]["intro2"] == "Mới"
    assert changed["intro"]["captions"]["intro1"] == sansale_intro.CAPTIONS["intro1"]
    assert changed["intro"]["variant"] == "long"
