"""The data of a "Săn Sale" video (sansale.py): what is accepted, what is refused, the render fingerprint, and the
list of what is wrong (the page's warning box)."""

import json
import shutil
import subprocess
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path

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


SAMPLES = Path(__file__).resolve().parents[2] / "remotion" / "sansale" / "episodes.json"


def test_every_sample_episode_of_the_template_is_accepted_and_kept_whole():
    """The template's own episodes (remotion/sansale/episodes.json, from its episodes.ts) are the api's source of truth
    for the shape: one the api refuses, or a key it drops, means the template changed and sansale.py did not follow."""
    samples = json.loads(SAMPLES.read_text(encoding="utf-8"))
    assert len(samples) >= 14
    for sample in samples:
        if sample.get("series") == "review":
            raw, kind, by_design = review_as_stored(sample), "sansale-review", REVIEW_NOT_STORED
        else:
            raw, kind, by_design = sample, "sansale-buildpc", set()
        kept = sansale.check_episode(raw, kind)
        lost = set(raw) - set(kept) - {"id"} - by_design
        assert not lost, f"{sample['id']}: sansale.py drops {sorted(lost)}"
        assert kept["variants"] == sample["variants"] and kept["hook"] == sample["hook"]


# A review stored by the api has no part (tap, slot, art, owned, next, poll) and keeps `cta` and `fitFor` inside `review`; the
# template reads `series`, `review.fit` and a top-level `cta`. The worker maps one to the other (a later PR).
REVIEW_NOT_STORED = {"tap", "slot", "art", "shortName", "callout", "owned", "next", "poll", "dims"}


def review_as_stored(sample: dict) -> dict:
    review = {key: value for key, value in sample["review"].items() if key != "fit"}
    review |= {"fitFor": sample["review"]["fit"], "cta": sample["cta"]}
    return {key: value for key, value in sample.items() if key not in ("series", "cta")} | {"review": review}


def test_the_review_sample_has_the_review_shape_and_the_cta_look():
    samples = {item["id"]: item for item in json.loads(SAMPLES.read_text(encoding="utf-8"))}
    sample = samples["Review-AulaAU75"]
    assert sample["series"] == "review" and sample["art"] == "keyboard" and sample["variants"]["outro"] == "cta"
    kept = sansale.check_episode(review_as_stored(sample), "sansale-review")
    assert kept["review"]["fitFor"] == sample["review"]["fit"] and kept["review"]["cta"] == sample["cta"]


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
