"""The data of a "Săn Sale" video (sansale.py): what is accepted, what is refused, the render fingerprint, and the
list of what is wrong (the page's warning box)."""

import json
import shutil
import subprocess
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from reels_api import sansale, sansale_review_checks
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
    "callout": {"label": "LGA1700", "sub": "KHỚP MAIN TUF B760M"},
    "next": "RAM",
    "poll": ["RAM", "SSD"],
    "specs": ["6 NHÂN / 12 LUỒNG", "BOOST 4.4 GHZ", "SOCKET LGA1700"],
    "oldPrice": 2_900_000,
    "dealPrice": 2_350_000,
    "stamp": "GIÁ SỐC",
    "captions": ["Một", "Hai", "Ba", "Bốn"],
}
SERIES = ("tap", "slot", "art", "shortName", "callout", "next", "poll")
REVIEW = {k: v for k, v in BUILD.items() if k not in SERIES} | {
    "review": {
        "pros": ["Chạy mát"],
        "cons": ["Hơi ồn"],
        "fit": ["Game", "Đồ hoạ"],
        "score": 8.5,
    },
    "cta": ["Link ở bình luận", "Theo dõi nhé"],
}
# A review a render accepts: three pros, a con and a feature with its own picture (docs/decisions/2026-12-08-review-publish-blocks.md).
REVIEW_READY = REVIEW | {
    "review": {**REVIEW["review"], "pros": ["Chạy mát", "Gõ êm", "Pin trâu"]},
    "features": [
        {"label": "WI-FI 6", "sub": "", "caption": "Có sẵn wifi.", "focus": None, "icon": "none", "photo_media": 1}
    ],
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


SAMPLES = Path(__file__).resolve().parents[2] / "remotion" / "sansale" / "episodes.json"


def test_every_sample_episode_of_the_template_is_accepted_and_kept_whole():
    """The template's own episodes (remotion/sansale/episodes.json, from its episodes.ts) are the api's source of truth
    for the shape: one the api refuses, or a key it drops, means the template changed and sansale.py did not follow."""
    samples = json.loads(SAMPLES.read_text(encoding="utf-8"))
    assert len(samples) >= 14
    for sample in samples:
        kept = sansale.check_episode(
            sample, "sansale-review" if sample.get("series") == "review" else "sansale-buildpc"
        )
        # `photo` of a sample is a file name in the template's public/ (Features-ShopPhoto); the api stores a product id there.
        lost = set(sample) - set(kept) - {"id", "photo"}
        assert not lost, f"{sample['id']}: sansale.py drops {sorted(lost)}"
        assert kept["variants"] == sample["variants"] and kept["hook"] == sample["hook"]


def test_the_review_sample_is_kept_whole_with_the_template_shape():
    samples = {item["id"]: item for item in json.loads(SAMPLES.read_text(encoding="utf-8"))}
    sample = samples["Review-AulaAU75"]
    assert sample["series"] == "review" and sample["art"] == "keyboard" and sample["variants"]["outro"] == "cta"
    kept = sansale.check_episode(sample, "sansale-review")
    for key in ("series", "art", "review", "cta", "callout", "shortName"):
        assert kept[key] == sample[key], key


def test_a_review_without_part_fields_gets_the_templates_fixed_ones_and_no_empty_problem():
    kept = sansale.check_episode(REVIEW, "sansale-review")
    assert (kept["series"], kept["tap"], kept["slot"], kept["art"], kept["next"], kept["poll"]) == (
        "review",
        0,
        "",
        "none",
        "",
        ["", ""],
    )
    assert kept["cta"] == REVIEW["cta"] and kept["review"]["fit"] == ["Game", "Đồ hoạ"]
    assert "fitFor" not in kept["review"]
    found = sansale.problems(kept, "sansale-review", now=NOW, rendered=None, post_title="t", has_affiliate=True)
    assert "empty" not in {item["id"] for item in found}


def test_the_samples_file_is_what_episodes_ts_exports():
    """Only where Node can read TypeScript (22.6+): the committed JSON is still what the template exports."""
    node = shutil.which("node")
    if node is None:
        return
    version = subprocess.run([node, "--version"], capture_output=True, text=True, check=True).stdout.strip()
    major, minor = (int(part) for part in version.lstrip("v").split(".")[:2])
    if (major, minor) < (22, 6):
        return  # an older Node cannot strip the types; the first test still checks the committed file
    flags = ["--experimental-strip-types"] if (major, minor) < (23, 6) else []
    folder = SAMPLES.parent
    out = subprocess.run(
        [node, *flags, "--no-warnings", "export-episodes.ts"],
        cwd=folder,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    assert json.loads(out) == json.loads(SAMPLES.read_text(encoding="utf-8")), (
        "remotion/sansale/episodes.json is out of date: run the command in export-episodes.ts"
    )


def test_a_review_has_a_checked_review_block():
    assert sansale.check_episode(REVIEW, "sansale-review")["review"]["score"] == 8.5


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


def test_a_review_without_a_score_is_a_draft_that_reports_and_blocks_no_score():
    draft = sansale.check_episode(
        {**REVIEW_READY, "review": {**REVIEW_READY["review"], "score": None}}, "sansale-review"
    )
    assert draft["review"]["score"] is None
    found = sansale.problems(draft, "sansale-review", now=NOW, rendered=None, post_title="t", has_affiliate=True)
    assert [(i["id"], i["message"]) for i in found if i["id"] == "no_score"] == [("no_score", "Chưa có điểm.")]
    assert [i["id"] for i in sansale.blocking(draft, "sansale-review")] == ["no_score"]


def test_a_new_review_look_is_aurora_without_a_review_before_and_differs_from_the_latest_one():
    assert sansale.pick_review_look(None) == 9
    aurora = {"theme": "aurora", "variants": {**sansale.look(9)[1], "outro": "cta"}}
    number = sansale.pick_review_look(aurora)
    theme, variants, _ = sansale.look(number)
    assert theme != "aurora"
    assert {k: v for k, v in variants.items() if k != "outro"} != {
        k: v for k, v in aurora["variants"].items() if k != "outro"
    }


FEATURE = {
    "label": "wi-fi 6",
    "sub": "KẾT NỐI KHÔNG DÂY",
    "caption": "Có sẵn wifi, khỏi mua card rời.",
    "focus": {"x": 0.08, "y": 0.1, "w": 0.3, "h": 0.55},
    "icon": "wifi",
}


def test_an_episode_without_features_or_fit_is_stored_as_before_and_keeps_its_fingerprint():
    kept = sansale.check_episode(BUILD, "sansale-buildpc")
    assert "features" not in kept and "fit" not in kept and "features" not in kept["variants"]
    # Empty ones are not stored either, so a video saved without scenes keeps the fingerprint of its last render.
    empty = sansale.check_episode(
        {**BUILD, "features": [], "fit": {"tags": [], "note": "", "caption": ""}}, "sansale-buildpc"
    )
    assert empty == kept and sansale.signature(empty, "sansale-buildpc") == sansale.signature(kept, "sansale-buildpc")


def test_features_are_checked_clamped_and_change_the_fingerprint():
    kept = sansale.check_episode(
        {**BUILD, "features": [FEATURE], "fit": {"tags": ["build pc mới", ""], "note": "", "caption": ""}},
        "sansale-buildpc",
    )
    assert kept["features"][0]["label"] == "WI-FI 6" and kept["features"][0]["focus"] == FEATURE["focus"]
    assert kept["fit"] == {"tags": ["BUILD PC MỚI"], "note": "", "caption": ""}
    off = sansale.check_episode(
        {**BUILD, "features": [{**FEATURE, "focus": {"x": 0.8, "y": -1, "w": 0.9, "h": 2}}]}, "sansale-buildpc"
    )
    assert off["features"][0]["focus"] == {"x": 0.8, "y": 0.0, "w": pytest.approx(0.2), "h": 1.0}
    assert sansale.signature(kept, "sansale-buildpc") != sansale.signature(
        sansale.check_episode(BUILD, "sansale-buildpc"), "sansale-buildpc"
    )
    split = sansale.check_episode(
        {**BUILD, "features": [FEATURE], "variants": {**BUILD["variants"], "features": "split"}}, "sansale-buildpc"
    )
    assert split["variants"]["features"] == "split"


@pytest.mark.parametrize(
    "change, said",
    [
        ({"features": [FEATURE] * 4}, "Tối đa 3 tính năng"),
        ({"features": [{**FEATURE, "label": "A" * 17}]}, "dài quá 16"),
        ({"features": [{**FEATURE, "sub": "một hai ba bốn năm"}]}, "tối đa 4 từ"),
        ({"features": [{**FEATURE, "caption": " ".join(["từ"] * 21)}]}, "tối đa 20 từ"),
        ({"features": [{**FEATURE, "icon": "rocket"}]}, "không có trong danh sách"),
        ({"features": [{**FEATURE, "focus": {"x": 0.1, "y": 0.1, "w": 0}}]}, "Tính năng 1: vùng nhấn"),
        ({"fit": {"tags": ["a", "b", "c", "d"], "note": "", "caption": ""}}, "Tối đa 3 chip"),
        ({"fit": {"tags": ["A" * 17], "note": "", "caption": ""}}, "dài quá 16"),
    ],
)
def test_features_that_do_not_fit_are_refused_by_field(change, said):
    assert said in refused({**BUILD, **change})


def test_a_feature_may_have_no_sub_caption_or_icon_but_needs_its_label_and_a_review_ignores_them():
    bare = {"label": "4 KHE RAM", "sub": "", "caption": "", "focus": None}
    kept = sansale.check_episode({**BUILD, "features": [bare]}, "sansale-buildpc")
    assert kept["features"][0]["icon"] == "none"
    found = sansale.problems(kept, "sansale-buildpc", now=NOW, rendered=None, post_title="t", has_affiliate=True)
    assert "empty" not in {item["id"] for item in found}
    nameless = sansale.check_episode({**BUILD, "features": [{**bare, "label": ""}]}, "sansale-buildpc", draft=True)
    found = sansale.problems(nameless, "sansale-buildpc", now=NOW, rendered=None, post_title="t", has_affiliate=True)
    assert "empty" in {item["id"] for item in found}
    # A review keeps its features, but its "Hợp với ai" is the "Hợp với" box of the quick review: a `fit` is dropped.
    review = sansale.check_episode({**REVIEW, "features": [FEATURE], "fit": {"tags": ["GAMING"]}}, "sansale-review")
    assert review["features"][0]["label"] == FEATURE["label"].upper() and "fit" not in review


def test_a_review_without_features_keeps_its_fingerprint_and_one_with_features_changes_it():
    plain = sansale.check_episode(REVIEW, "sansale-review")
    assert "features" not in plain and sansale.seconds(plain) == 15.0
    with_one = sansale.check_episode({**REVIEW, "features": [FEATURE]}, "sansale-review")
    assert sansale.signature(with_one, "sansale-review") != sansale.signature(plain, "sansale-review")
    assert sansale.seconds(with_one) == 18.2


def test_a_review_warns_by_its_length_not_by_the_extras():
    def warned(episode, **more):
        found = sansale.problems(
            episode, "sansale-review", now=NOW, rendered=None, post_title="t", has_affiliate=True, **more
        )
        return {item["id"] for item in found}

    three = sansale.check_episode({**REVIEW, "features": [FEATURE] * 3}, "sansale-review")
    plain = sansale.check_episode(REVIEW, "sansale-review")
    assert "review_short" in warned(plain) and "extras_long" not in warned(three)
    assert "review_short" in warned(three)  # 24.6 s without a voice is still under 25
    assert not {"review_short", "review_long"} & warned(three, length=40.0)
    assert "review_long" in warned(three, length=51.0)


def test_the_scenes_after_the_price_add_their_frames_and_warn_when_too_long():
    one = sansale.check_episode({**BUILD, "features": [FEATURE]}, "sansale-buildpc")
    assert sansale.extra_frames(one) == 96
    long_caption = {**FEATURE, "caption": " ".join(["từ"] * 13)}
    fit = {"tags": ["GAMING"], "note": "", "caption": ""}
    assert (
        sansale.extra_frames(
            sansale.check_episode({**BUILD, "features": [long_caption], "fit": fit}, "sansale-buildpc")
        )
        == 120 + 90
    )
    full = sansale.check_episode({**BUILD, "features": [long_caption] * 3, "fit": fit}, "sansale-buildpc")
    assert sansale.extra_frames(full) == 3 * 120 + 90
    found = sansale.problems(full, "sansale-buildpc", now=NOW, rendered=None, post_title="t", has_affiliate=True)
    assert "extras_long" in {item["id"] for item in found}
    assert "extras_long" not in {
        item["id"]
        for item in sansale.problems(one, "sansale-buildpc", now=NOW, rendered=None, post_title="t", has_affiliate=True)
    }
    assert "extras_long" not in {item["id"] for item in sansale.blocking(full, "sansale-buildpc")}


def test_the_length_of_an_episode_counts_the_scenes_after_the_price():
    plain = sansale.check_episode(BUILD, "sansale-buildpc")
    assert sansale.seconds(plain) == 15.0
    long_caption = {**FEATURE, "caption": " ".join(["từ"] * 13)}
    fit = {"tags": ["GAMING"], "note": "", "caption": ""}
    full = sansale.check_episode({**BUILD, "features": [FEATURE, long_caption, FEATURE], "fit": fit}, "sansale-buildpc")
    assert sansale.seconds(full) == 28.4  # 450 + 96 + 120 + 96 + 90 frames at 30 per second


def test_the_template_and_the_api_agree_on_the_frames_of_the_extra_scenes():
    samples = {item["id"]: item for item in json.loads(SAMPLES.read_text(encoding="utf-8"))}
    full = sansale.check_episode(samples["Features-TufB760M"], "sansale-buildpc")
    assert sansale.extra_frames(full) == 96 + 120 + 96 + 90  # the second caption has 13 words
    source = (SAMPLES.parent / "src" / "episodes.ts").read_text(encoding="utf-8")
    for name, value in (("FEATURE_FRAMES", 96), ("FEATURE_LONG_FRAMES", 120), ("FIT_FRAMES", 90)):
        assert f"export const {name} = {value};" in source


def test_the_fingerprint_follows_only_what_the_render_reads():
    episode = sansale.check_episode(BUILD, "sansale-buildpc")
    first = sansale.signature(episode, "sansale-buildpc")
    assert sansale.signature({**episode, "priced_at": NOW.isoformat()}, "sansale-buildpc") == first
    assert sansale.signature({**episode, "hook": ["A", "B", "C"]}, "sansale-buildpc") != first
    # A new template (colours, font, motion) needs a new render too.
    assert sansale.signature({**episode, "theme": "aurora"}, "sansale-buildpc") != first
    changed = {**episode, "variants": {**episode["variants"], "hook": "slam"}}
    assert sansale.signature(changed, "sansale-buildpc") != first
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


def test_a_draft_keeps_what_is_half_typed_and_the_problems_say_so():
    typed = {**BUILD, "hook": ["", "GIẢM", "550K?!"], "dealPrice": 3_000_000}
    assert "Hãy nhập hook" in refused(typed)
    draft = sansale.check_episode(typed, "sansale-buildpc", draft=True)
    assert draft["hook"][0] == "" and draft["dealPrice"] == 3_000_000
    got = found(draft)
    assert set(got) == {"empty", "price_order"} and got["price_order"]["field"] == "sansale-price"


def test_a_draft_still_refuses_what_cannot_be_kept():
    assert "giá deal" in refused({**BUILD, "dealPrice": "abc"})
    for change in ({"theme": "nope"}, {"hook": ["a", "b"]}, {"oldPrice": 5}, {"tap": 9}):
        with pytest.raises(ApiError):
            sansale.check_episode({**BUILD, **change}, "sansale-buildpc", draft=True)


def test_a_partial_change_keeps_the_other_fields_of_an_object():
    episode = sansale.check_episode(BUILD, "sansale-buildpc")
    new = sansale.merged(episode, {"variants": {"hook": "slam"}, "stamp": "HOT"})
    assert new["variants"] == {**episode["variants"], "hook": "slam"} and new["stamp"] == "HOT"
    assert new["hook"] == episode["hook"]
    assert sansale.merged(episode, {"hook": ["A", "B", "C"]})["hook"] == ["A", "B", "C"]


def test_the_ten_looks_are_the_templates_own():
    """sansale.LOOKS is a copy of TEMPLATES in the template's episodes.ts (through its export): a look added or changed
    there and not here fails this test."""
    samples = [item for item in json.loads(SAMPLES.read_text(encoding="utf-8")) if item["id"].startswith("Mau")]
    assert [(s["theme"], s["variants"], s["fx"]["transition"]) for s in samples] == [
        (theme, variants, transition) for theme, variants, transition in sansale.LOOKS
    ]


def test_a_look_is_picked_that_differs_from_the_episode_before():
    assert sansale.pick_look(None, 3) == 3
    previous = {"theme": sansale.LOOKS[2][0], "variants": sansale.LOOKS[2][1]}
    number = sansale.pick_look(previous, 3)
    theme, variants, _ = sansale.look(number)
    assert number != 3 and theme != previous["theme"] and variants != previous["variants"]
    with pytest.raises(ApiError):
        sansale.look(11)


def test_the_look_of_the_episode_before_is_kept_as_stored():
    previous = {
        "theme": "hoPhach",
        "variants": {**sansale.LOOKS[2][1], "features": "split"},
        "fx": {"transition": "blinds", "rays": True},
    }
    theme, variants, transition = sansale.same_look(previous)
    assert (theme, transition) == ("hoPhach", "blinds") and variants == sansale.LOOKS[2][1]
    odd = sansale.same_look({**previous, "fx": {"transition": "nope"}})
    assert odd[2] == sansale.LOOKS[0][2]


def test_blocking_lists_only_what_a_render_must_not_start_with():
    assert sansale.blocking(deepcopy(BUILD), "sansale-buildpc") == []
    empty = {**deepcopy(BUILD), "brand": ""}
    cut = sansale.check_episode(empty, "sansale-buildpc", draft=True)
    assert [item["id"] for item in sansale.blocking(cut, "sansale-buildpc")] == ["empty"]


def test_a_photo_is_a_product_id_and_changes_the_fingerprint():
    kept = sansale.check_episode({**deepcopy(BUILD), "photo": 7}, "sansale-buildpc")
    assert kept["photo"] == 7
    for bad in (None, 0, -1, True, "7"):
        assert "photo" not in sansale.check_episode({**deepcopy(BUILD), "photo": bad}, "sansale-buildpc")
    plain = sansale.check_episode(deepcopy(BUILD), "sansale-buildpc")
    assert sansale.signature(kept, "sansale-buildpc") != sansale.signature(plain, "sansale-buildpc")


def test_a_review_draft_from_a_product_is_kept_and_only_its_texts_are_missing():
    from reels_api.models import AffiliateProduct
    from reels_api.sansale_review import episode_for_product

    product = AffiliateProduct(id=7, name="Bàn phím cơ Aula AU75", price=1_119_000, image_key="x")
    kept = sansale.check_episode(episode_for_product(product, 1_399_000), "sansale-review", draft=True)
    assert (kept["photo"], kept["series"], kept["variants"]["outro"], kept["art"]) == (7, "review", "cta", "none")
    assert kept["hook"][2] == "280K" and "*AU75*" in kept["brand"]
    found = sansale.problems(kept, "sansale-review", now=NOW, rendered=None, post_title="t", has_affiliate=True)
    # the drafted hook still names the model: the reminder tells the member to word it as a hook
    assert {item["id"] for item in found} == {
        "empty",
        "no_score",
        "review_short",
        "hook_model",
        "review_no_feature",
        "review_few_pros",
        "review_no_con",
    }


def test_a_typed_affiliate_link_is_kept_when_it_is_a_web_address_and_never_renders():
    kept = sansale.check_episode({**BUILD, "buy_link": "  https://s.shopee.vn/abc  "}, "sansale-buildpc")
    assert kept["buy_link"] == "https://s.shopee.vn/abc"
    assert "buy_link" not in sansale.check_episode(BUILD, "sansale-buildpc")
    assert "buy_link" not in sansale.check_episode({**BUILD, "buy_link": "  "}, "sansale-buildpc")
    assert sansale.signature(kept, "sansale-buildpc") == sansale.signature(
        sansale.check_episode(BUILD, "sansale-buildpc"), "sansale-buildpc"
    )
    for bad in ("shopee.vn/abc", "https://", "https://a b", "ftp://x.vn/a", "https://" + "a" * 500):
        with pytest.raises(ApiError):
            sansale.check_episode({**BUILD, "buy_link": bad}, "sansale-buildpc")


def _review_reminders(**changes):
    episode = sansale.check_episode({**REVIEW, **changes}, "sansale-review")
    found = sansale.problems(episode, "sansale-review", now=NOW, rendered=None, post_title="t", has_affiliate=True)
    return {item["id"]: item for item in found}


def test_review_reminders_stay_quiet_on_a_clean_review():
    assert (
        not {"hook_words", "hook_model", "pro_repeats_spec", "fit_everyone", "price_caption"}
        & _review_reminders().keys()
    )


def test_review_hook_with_too_many_words_or_the_model_is_reminded():
    assert "hook_words" in _review_reminders(hook=["PHÍM CƠ CÓ NÚM XOAY", "MÀ CHỈ", "CHỈ 1 TRIỆU 3 THÔI ĐẤY"])
    found = _review_reminders(brand="AULA *AU75*", hook=["AU75", "GIẢM", "89K"])
    assert found["hook_model"]["field"] == "sansale-hook-1"


def test_review_pro_that_repeats_a_spec_is_reminded():
    spec = REVIEW["specs"][0]
    found = _review_reminders(review={**REVIEW["review"], "pros": [spec.lower()]})
    assert found["pro_repeats_spec"]["field"] == "sansale-pro-1"


def test_review_fit_for_everyone_is_reminded():
    found = _review_reminders(review={**REVIEW["review"], "fit": ["Mọi người", "Game"]})
    assert "fit_everyone" in found


@pytest.mark.parametrize(
    ("caption", "reminded"),
    [
        ("Shop lớn bán 1,4 triệu", True),
        ("Shop lớn bán gần 1,4 triệu", False),
        ("Giá chỉ 1,31 triệu", False),
        ("Sàn khác 1.400.000đ", True),
        ("Sàn khác 1.399.000đ", False),
    ],
)
def test_review_caption_price_must_match_the_price_box(caption, reminded):
    captions = [caption, *REVIEW["captions"][1:]]
    found = _review_reminders(oldPrice=1_399_000, dealPrice=1_310_000, captions=captions)
    assert ("price_caption" in found) is reminded


def test_a_review_takes_five_features_and_a_build_pc_only_three():
    kept = sansale.check_episode({**REVIEW, "features": [FEATURE] * 5}, "sansale-review")
    assert len(kept["features"]) == 5
    with pytest.raises(ApiError, match="Tối đa 5 tính năng"):
        sansale.check_episode({**REVIEW, "features": [FEATURE] * 6}, "sansale-review")
    with pytest.raises(ApiError, match="Tối đa 3 tính năng"):
        sansale.check_episode({**BUILD, "features": [FEATURE] * 4}, "sansale-buildpc")


def test_a_feature_keeps_its_source_and_star_and_at_most_two_are_stars():
    item = {**FEATURE, "photo_media": 3, "source": "  Tự chụp ", "star": True}
    kept = sansale.check_episode({**REVIEW, "features": [item, FEATURE]}, "sansale-review")
    assert kept["features"][0]["source"] == "Tự chụp" and kept["features"][0]["star"] is True
    assert "source" not in kept["features"][1] and "star" not in kept["features"][1]
    with pytest.raises(ApiError, match="Tối đa 2 tính năng ăn tiền"):
        sansale.check_episode({**REVIEW, "features": [{**FEATURE, "star": True}] * 3}, "sansale-review")
    with pytest.raises(ApiError, match="chỉ có bật hoặc tắt"):
        sansale.check_episode({**REVIEW, "features": [{**FEATURE, "star": "yes"}]}, "sansale-review")


def test_a_star_feature_lasts_as_long_as_a_long_caption_and_its_source_is_not_rendered():
    plain = sansale.check_episode({**REVIEW, "features": [FEATURE]}, "sansale-review")
    star = sansale.check_episode({**REVIEW, "features": [{**FEATURE, "star": True}]}, "sansale-review")
    assert sansale.extra_frames(star) == sansale.FEATURE_LONG_FRAMES > sansale.extra_frames(plain)
    sourced = sansale.check_episode({**REVIEW, "features": [{**FEATURE, "source": "Hãng"}]}, "sansale-review")
    assert sansale.signature(sourced, "sansale-review") == sansale.signature(plain, "sansale-review")


def test_review_feature_with_a_picture_but_no_source_is_reminded():
    found = _review_reminders(features=[{**FEATURE, "photo_media": 3}])
    assert found["feature_no_source"]["field"] == "sansale-feature-1-source"
    assert "feature_no_source" not in _review_reminders(features=[{**FEATURE, "photo_media": 3, "source": "Hãng"}])


def test_review_product_voice_over_six_seconds_is_reminded():
    episode = sansale.check_episode(REVIEW, "sansale-review")

    def ids(seconds):
        found = sansale.problems(
            episode,
            "sansale-review",
            now=NOW,
            rendered=None,
            post_title="t",
            has_affiliate=True,
            product_seconds=seconds,
        )
        return {item["id"] for item in found}

    assert "product_voice_long" in ids(6.5)
    assert "product_voice_long" not in ids(6.0) | ids(None)


def _blocked(**changes):
    episode = sansale.check_episode({**REVIEW_READY, **changes}, "sansale-review", draft=True)
    return [item["id"] for item in sansale.blocking(episode, "sansale-review")]


def test_a_ready_review_is_not_blocked_and_each_gap_blocks_the_render():
    assert _blocked() == []
    assert _blocked(features=[]) == ["review_no_feature"]
    assert _blocked(features=[{**REVIEW_READY["features"][0], "photo_media": None}]) == ["feature_no_photo"]
    assert _blocked(review={**REVIEW["review"], "pros": ["Chạy mát", "Gõ êm"]}) == ["review_few_pros"]
    assert "review_no_con" in _blocked(review={**REVIEW_READY["review"], "cons": [""]})  # an empty box blocks too


def test_a_review_of_a_minute_or_more_is_blocked_and_a_build_pc_never_is():
    long = [{**REVIEW_READY["features"][0], "star": True}] * 2 + [REVIEW_READY["features"][0]] * 3
    assert _blocked(features=long) == []  # five features: 15 + 2 x 4.0 + 3 x 3.2 s, well under a minute
    assert "review_over" in [i["id"] for i in sansale_review_checks.blockers(REVIEW_READY, 60)]
    assert "review_over" not in [i["id"] for i in sansale_review_checks.blockers(REVIEW_READY, 59.9)]
    assert sansale.blocking(sansale.check_episode(BUILD, "sansale-buildpc"), "sansale-buildpc") == []


def test_a_review_keeps_con_levels_and_not_fit_labels_and_refuses_what_does_not_fit():
    review = {**REVIEW["review"], "conLevels": ["đáng cân nhắc"], "notFit": ["  Người cần pin trâu ", ""]}
    kept = sansale.check_episode({**REVIEW, "review": review}, "sansale-review")["review"]
    assert kept["conLevels"] == ["đáng cân nhắc"] and kept["notFit"] == ["Người cần pin trâu"]
    bare = sansale.check_episode(
        {**REVIEW, "review": {**REVIEW["review"], "conLevels": [""], "notFit": []}}, "sansale-review"
    )
    assert "conLevels" not in bare["review"] and "notFit" not in bare["review"]
    for bad, said in [
        ({"conLevels": ["to tướng"]}, "ức độ nhược điểm"),
        ({"conLevels": ["nhẹ", "vừa"]}, "khớp số nhược điểm"),
        ({"notFit": ["a", "b", "c"]}, "Tối đa 2 nhãn"),
    ]:
        assert said in refused({**REVIEW, "review": {**REVIEW["review"], **bad}}, "sansale-review")


def test_a_not_fit_label_for_everyone_is_reminded():
    found = _review_reminders(review={**REVIEW["review"], "notFit": ["Tất cả mọi người"]})
    assert "fit_everyone" in found
