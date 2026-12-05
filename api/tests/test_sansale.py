"""The data of a "Săn Sale" video (sansale.py): what is accepted, what is refused, the render fingerprint, and the
list of what is wrong (the page's warning box)."""

from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest

from reels_api import sansale
from reels_api.errors import ApiError

NOW = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)

BUILD = {
    "tap": 2,
    "theme": "cyberTim",
    "variants": {"hook": "slide", "product": "specs", "price": "bars", "outro": "poll"},
    "slot": "CPU",
    "art": "cpu",
    "hook": ["CPU 6 NHÂN", "GIẢM", "550K?!"],
    "brand": "INTEL CORE *I5-12400F*",
    "shortName": "i5-12400F",
    "specs": ["6 NHÂN / 12 LUỒNG", "BOOST 4.4 GHZ", "SOCKET LGA1700"],
    "oldPrice": 2_900_000,
    "dealPrice": 2_350_000,
    "stamp": "GIÁ SỐC",
    "captions": ["Một", "Hai", "Ba", "Bốn"],
}
REVIEW = {k: v for k, v in BUILD.items() if k not in ("tap", "slot", "art", "shortName")} | {
    "review": {
        "pros": ["Chạy mát"],
        "cons": ["Hơi ồn"],
        "fitFor": ["Game", "Đồ hoạ"],
        "score": 8.5,
        "cta": ["Link ở bình luận", "Theo dõi nhé"],
    }
}


def refused(raw, kind="sansale-buildpc") -> str:
    with pytest.raises(ApiError) as caught:
        sansale.check_episode(raw, kind)
    assert caught.value.status == 422 and caught.value.code == "invalid_sansale"
    return caught.value.message


def test_a_build_pc_episode_is_kept_as_the_template_reads_it():
    episode = sansale.check_episode({**BUILD, "junk": 1}, "sansale-buildpc")
    assert "junk" not in episode and episode["owned"] == []
    assert episode["slot"] == "CPU" and episode["variants"]["price"] == "bars"


def test_a_review_has_no_series_fields_and_a_checked_review_block():
    episode = sansale.check_episode(REVIEW, "sansale-review")
    assert "tap" not in episode and "slot" not in episode
    assert episode["review"]["score"] == 8.5


def test_other_kinds_have_no_sansale_data():
    assert "không có dữ liệu" in refused(BUILD, "chia-canh")


@pytest.mark.parametrize(
    ("change", "said"),
    [
        ({"theme": "nope"}, "Bộ màu"),
        ({"hook": ["một", "hai"]}, "Hook cần đúng 3"),
        ({"specs": ["a", "b"]}, "Thông số cần đúng 3"),
        ({"tap": 9}, "từ 1 đến 8"),
        ({"dealPrice": 2_900_000}, "thấp hơn"),
        ({"oldPrice": 5}, "giá tham khảo"),
        ({"slot": "CHAIR"}, "Ô linh kiện"),
        ({"captions": ["a", "b", "c"]}, "Phụ đề cần đúng 4"),
        ({"variants": {"hook": "slam"}}, "Kiểu product"),
    ],
)
def test_a_bad_build_pc_episode_says_what_to_fix(change, said):
    assert said in refused({**BUILD, **change})


def test_a_review_score_goes_by_halves_up_to_ten():
    for score in (-1, 10.5, 7.3):
        assert "Điểm" in refused({**REVIEW, "review": {**REVIEW["review"], "score": score}}, "sansale-review")
    assert "Ưu điểm cần từ 1 đến 3" in refused(
        {**REVIEW, "review": {**REVIEW["review"], "pros": ["a", "b", "c", "d"]}}, "sansale-review"
    )


def test_the_fingerprint_follows_only_what_the_render_reads():
    episode = sansale.check_episode(BUILD, "sansale-buildpc")
    first = sansale.signature(episode, "sansale-buildpc")
    assert sansale.signature({**episode, "priced_at": NOW.isoformat()}, "sansale-buildpc") == first
    assert sansale.signature({**episode, "hook": ["A", "B", "C"]}, "sansale-buildpc") != first
    assert sansale.signature(episode, "sansale-review") != first
    assert not sansale.is_outdated(episode, "sansale-buildpc", first)
    assert sansale.is_outdated(episode, "sansale-buildpc", None)


def found(episode, **over):
    args = {"now": NOW, "rendered": None, "post_title": "Tiêu đề", "has_affiliate": True} | over
    return {item["id"]: item for item in sansale.problems(episode, "sansale-buildpc", **args)}


def test_a_good_episode_has_nothing_wrong():
    assert found(sansale.check_episode(BUILD, "sansale-buildpc")) == {}


def test_each_problem_names_the_input_to_fix():
    episode = deepcopy(sansale.check_episode(BUILD, "sansale-buildpc"))
    episode["hook"][1] = "MỘT DÒNG HOOK QUÁ DÀI"
    episode["specs"][2] = "MỘT THÔNG SỐ RẤT RẤT RẤT DÀI DÒNG"
    episode["priced_at"] = (NOW - timedelta(hours=25)).isoformat()
    got = found(episode, rendered="old", post_title=" ", has_affiliate=False)
    assert set(got) == {"hook_long", "spec_long", "price_old", "outdated", "no_title", "no_affiliate"}
    assert got["hook_long"]["field"] == "sansale-hook-2" and "21" in got["hook_long"]["message"]
    assert got["spec_long"]["field"] == "sansale-spec-3"
    assert got["price_old"]["field"] == "sansale-price"


def test_a_video_never_rendered_is_not_called_outdated():
    assert "outdated" not in found(sansale.check_episode(BUILD, "sansale-buildpc"), rendered=None)


def test_the_brand_loses_its_colour_marks():
    assert sansale.plain_brand("INTEL CORE *I5-12400F*") == "INTEL CORE I5-12400F"
