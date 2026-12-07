"""The shop a Review says it was hunted at (sansale_shop.py): the deal price said as the channel says it, the closing
scene's default words, and what follows a change of shop or price. No database."""

import pytest
from test_sansale import REVIEW

from reels_api import sansale, sansale_shop


@pytest.mark.parametrize(
    ("price", "said"),
    [
        (1_310_000, "một củ ba mốt"),
        (2_900_000, "hai củ chín"),
        (650_000, "sáu trăm năm mươi nghìn"),
        (1_350_000, "một củ ba lăm"),
        (1_000_000, "một củ"),
        (605_000, "sáu trăm lẻ năm nghìn"),
        (615_000, "sáu trăm mười lăm nghìn"),
        (1_119_000, "một củ 119 nghìn"),  # no short way to say it: the handbook's wording
    ],
)
def test_the_deal_price_is_said_as_the_channel_says_it(price, said):
    assert sansale_shop.deal_words(price) == said


def test_the_closing_words_name_the_shop_and_never_the_platform():
    caption, spoken = sansale_shop.closing("sansale-review", "Flash Titan", "Aula AU75", 1_310_000)
    assert caption == "Giá này săn ở shop Flash Titan, link ở bình luận ghim!"
    assert spoken == (
        "Aula AU75 này mình săn được một củ ba mốt ở shop Flash Titan, link mình để ở bình luận ghim nhé anh em."
    )
    assert "Shopee" not in caption + spoken
    # No shop: the old caption and nothing special to say. A video that is not a Review has no such words.
    assert sansale_shop.closing("sansale-review", "  ", "Aula", 1_310_000) == ("Link mua ở bình luận ghim nhé!", "")
    assert sansale_shop.closing("sansale-buildpc", "Flash Titan", "CPU", 1_310_000) is None


def episode(**more):
    return sansale.check_episode({**REVIEW, **more}, "sansale-review", draft=True)


def test_a_new_shop_or_price_makes_the_default_words_again():
    base = episode(shop="Flash Titan", say_shop=True, dealPrice=1_310_000, oldPrice=1_399_000, shortName="Aula AU75")
    caption, spoken = sansale_shop.closing("sansale-review", "Flash Titan", "Aula AU75", 1_310_000)
    base = {**base, "captions": [*base["captions"][:3], caption], "voice": {"on": True, "lines": {"outro": spoken}}}
    changed = sansale_shop.follow(base, {**base, "shop": "Hoàng Hà", "dealPrice": 1_290_000}, "sansale-review")
    assert changed["captions"][3] == "Giá này săn ở shop Hoàng Hà, link ở bình luận ghim!"
    assert "một củ hai chín ở shop Hoàng Hà" in changed["voice"]["lines"]["outro"]  # the new price, too
    assert changed["voice"]["on"] is True
    # The shop taken away: the plain caption comes back and the spoken line goes (the caption is read).
    gone = sansale_shop.follow(base, {k: v for k, v in base.items() if k != "shop"}, "sansale-review")
    assert gone["captions"][3] == "Link mua ở bình luận ghim nhé!" and "outro" not in gone["voice"]["lines"]


def test_the_shop_is_named_only_while_it_is_ticked():
    base = episode(shop="Flash Titan", captions=[*REVIEW["captions"][:3], sansale_shop.NO_SHOP_CAPTION])
    assert "say_shop" not in base and sansale_shop.named_shop(base) == ""
    on = sansale_shop.follow(base, {**base, "say_shop": True}, "sansale-review")
    assert on["captions"][3] == "Giá này săn ở shop Flash Titan, link ở bình luận ghim!"
    assert "ở shop Flash Titan" in on["voice"]["lines"]["outro"]
    off = sansale_shop.follow(on, {k: v for k, v in on.items() if k != "say_shop"}, "sansale-review")
    assert off["captions"][3] == "Link mua ở bình luận ghim nhé!" and "voice" not in off
    # The shop's name typed while it is not ticked changes nothing in the words.
    assert sansale_shop.follow(base, {**base, "shop": "Hoàng Hà"}, "sansale-review") is not None
    assert sansale_shop.follow(base, {**base, "shop": "Hoàng Hà"}, "sansale-review")["captions"] == base["captions"]


def test_words_the_member_wrote_are_never_replaced():
    base = episode(shop="Flash Titan", say_shop=True)
    mine = {
        **base,
        "captions": [*base["captions"][:3], "Câu của tôi"],
        "voice": {"on": False, "lines": {"outro": "Lời của tôi"}},
    }
    kept = sansale_shop.follow(base, {**mine, "shop": "Hoàng Hà"}, "sansale-review")
    assert kept["captions"][3] == "Câu của tôi" and kept["voice"]["lines"]["outro"] == "Lời của tôi"
    # Nothing changed about the shop, the price or the name: the episode comes back as it is.
    assert sansale_shop.follow(mine, mine, "sansale-review") is mine
