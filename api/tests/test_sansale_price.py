"""The hook's accent line and the figures in a Build PC episode's words follow its two prices (sansale_price.py). No
database."""

import pytest
from test_sansale import BUILD

from reels_api import sansale, sansale_price


def episode(**more):
    base = {
        **BUILD,
        "oldPrice": 3_680_000,
        "dealPrice": 2_760_000,
        "hook": ["MAINBOARD", "GIẢM", "25%"],
        "specs": ["MAINBOARD TUF", "DEAL 2.760.000Đ", "SÀN KHÁC 3.680.000Đ"],
        "captions": [
            "Món đầu tiên: main, áp mã giảm luôn 25%!",
            "ASUS TUF GAMING B760M-PLUS D4",
            "Chưa áp mã 3.680.000đ. Áp mã còn 2.760.000đ! Rẻ đi 920 nghìn, BH 3 năm.",
            "Mở khoá món thứ nhất.",
        ],
        "voice": {"on": True, "lines": {"hook": "Áp mã xong, giảm luôn hai mươi lăm phần trăm anh em ạ!"}},
    }
    return sansale.check_episode({**base, **more}, "sansale-buildpc", draft=True)


def after(before, **patch):
    new = sansale.check_episode(sansale.merged(before, patch), "sansale-buildpc", draft=True)
    return sansale_price.follow(before, new, patch, "sansale-buildpc")


def test_the_percent_and_the_money_saved_are_worked_out_from_the_prices():
    assert sansale_price.percent(3_680_000, 2_760_000) == 25
    assert sansale_price.percent(2_000_000, 2_000_000) == 0
    assert sansale_price.hook_line("percent", 3_680_000, 2_760_000) == "25%"  # no "?!" on either kind
    assert sansale_price.hook_line("money", 3_680_000, 2_760_000) == "920K"
    assert sansale_price.hook_line("money", 1_000_500, 1_000_000) == "RẺ HƠN"


@pytest.mark.parametrize(("value", "said"), [(25, "hai mươi lăm"), (31, "ba mươi mốt"), (10, "mười"), (7, "bảy")])
def test_a_percent_is_said_in_words(value, said):
    assert sansale_price.say_percent(value) == f"{said} phần trăm"


def test_a_new_deal_price_changes_every_figure_that_repeats_it():
    made = after(episode(), dealPrice=2_576_000)  # 30% cheaper, 1_104_000 saved
    assert made["hook"] == ["MAINBOARD", "GIẢM", "30%"]
    assert made["specs"][1:] == ["DEAL 2.576.000Đ", "SÀN KHÁC 3.680.000Đ"]
    assert made["captions"][0] == "Món đầu tiên: main, áp mã giảm luôn 30%!"
    assert made["captions"][2] == "Chưa áp mã 3.680.000đ. Áp mã còn 2.576.000đ! Rẻ đi 1104 nghìn, BH 3 năm."
    assert made["voice"]["lines"]["hook"] == "Áp mã xong, giảm luôn ba mươi phần trăm anh em ạ!"


def test_a_price_that_now_equals_another_old_figure_is_not_changed_twice():
    # The reference price goes to 3.720.000 and the deal price to the old reference price: one pass, so the new deal
    # price is not taken for an old figure and changed again.
    made = after(episode(), oldPrice=3_720_000, dealPrice=3_680_000)
    assert made["captions"][2].startswith("Chưa áp mã 3.720.000đ. Áp mã còn 3.680.000đ!")


def test_the_money_accent_line_follows_while_it_is_still_what_the_old_prices_made():
    before = episode(hook=["MAINBOARD", "GIẢM", "920K"])
    assert after(before, dealPrice=2_680_000)["hook"][2] == "1000K"
    assert after(before, dealPrice=2_680_000)["hook_mode"] == "money"


def test_choosing_the_kind_of_accent_line_makes_it_again_and_a_typed_line_wins():
    before = episode(hook=["MAINBOARD", "GIẢM", "920K"])
    assert after(before, hook_mode="percent")["hook"][2] == "25%"
    assert after(episode(), hook_mode="money")["hook"][2] == "920K"
    typed = after(episode(), hook_mode="money", hook=["MAINBOARD", "GIẢM", "SỐC"])
    assert typed["hook"][2] == "SỐC"


def test_an_accent_line_a_member_wrote_is_kept_when_the_price_changes():
    made = after(episode(hook=["MAINBOARD", "GIẢM", "SỐC"]), dealPrice=2_576_000)
    assert made["hook"][2] == "SỐC"


def test_a_change_that_is_not_a_price_leaves_the_episode_alone():
    before = episode()
    assert after(before, stamp="HOT") == sansale.check_episode(
        sansale.merged(before, {"stamp": "HOT"}), "sansale-buildpc", draft=True
    )


def test_only_a_sansale_episode_follows():
    before = episode()
    new = {**before, "dealPrice": 2_576_000}
    assert sansale_price.follow(before, new, {}, "article") == new


def test_a_text_that_still_says_an_old_figure_is_warned_about():
    stale = episode(captions=["Giảm 25%!", "x", "y", "z"], dealPrice=2_576_000)
    assert sansale_price.stale(stale) == ["sansale-hook-3", "sansale-caption-1"]  # the hook still says 25% too
    assert sansale_price.stale(episode()) == []


def test_a_line_an_older_episode_has_with_the_exclamation_keeps_it_and_still_follows():
    before = episode(hook=["MAINBOARD", "GIẢM", "920K?!"])
    assert after(before, dealPrice=2_576_000)["hook"][2] == "1104K?!"


def review_after(before, **patch):
    new = sansale.check_episode(sansale.merged(before, patch), "sansale-review", draft=True)
    return sansale_price.follow(before, new, patch, "sansale-review")


def review_episode(**more):
    from test_sansale import REVIEW

    return sansale.check_episode(
        {**REVIEW, "oldPrice": 3_680_000, "dealPrice": 2_760_000, "hook": ["LAPTOP", "GIẢM", "920K"], **more},
        "sansale-review",
        draft=True,
    )


def test_a_review_keeps_the_kind_of_accent_line_and_follows_the_prices():
    before = review_episode()
    assert review_after(before, hook_mode="percent")["hook"][2] == "25%"
    assert review_after(before, hook_mode="percent")["hook_mode"] == "percent"
    assert review_after(before, dealPrice=2_680_000)["hook"][2] == "1000K"
    typed = review_after(before, hook_mode="percent", hook=["LAPTOP", "GIẢM", "SỐC"])
    assert typed["hook"][2] == "SỐC"
