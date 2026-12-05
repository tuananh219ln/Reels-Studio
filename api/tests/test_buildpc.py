"""The "Săn Sale Build PC" scenes (buildpc.py): themes, the deal and features markup, and what is refused. No database
or HyperFrames needed: the markup is checked the way the app checks it before it is stored (motion.check_markup)."""

import pytest

from reels_api import buildpc, motion
from reels_api.errors import ApiError

DEAL = {
    "reference": 3_700_000,
    "price": 2_700_000,
    "saving_text": "700.000 – 1.000.000đ",
    "tags": ["HÀNG MỚI", "CHÍNH HÃNG", "BẢO HÀNH 36 THÁNG"],
    "note": "Giá có thể thay đổi",
}
FEATURES = {
    "features": [
        {
            "title": "4 × DDR4 DIMM",
            "sub": "4 khe RAM",
            "zoom": [0.5, 0.05, 0.45, 0.6],
            "highlight": [[0.53, 0.1, 0.27, 0.5]],
        },
        {
            "title": "Tản nhiệt VRM",
            "sub": "Khối tản đầy đặn",
            "highlight": [[0.02, 0.05, 0.2, 0.4], [0.15, 0.02, 0.4, 0.12]],
        },
    ]
}


def refused(build, data, seconds):
    with pytest.raises(ApiError) as caught:
        build(data, buildpc.load_theme(), seconds)
    assert caught.value.status == 422
    return caught.value.message


def test_a_theme_extends_another_and_keeps_the_rest(monkeypatch, tmp_path):
    (tmp_path / "red-hud.json").write_text(
        (buildpc.THEMES / "red-hud.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (tmp_path / "blue.json").write_text(
        '{"name":"blue","extends":"red-hud","colors":{"accent":"#00C2FF"},"motion":{"in":{"dur":0.4}}}',
        encoding="utf-8",
    )
    monkeypatch.setattr(buildpc, "THEMES", tmp_path)
    buildpc._load.cache_clear()
    try:
        theme = buildpc.load_theme("blue")
    finally:
        buildpc._load.cache_clear()  # the next test reads the real folder again
    assert theme["colors"]["accent"] == "#00C2FF"
    assert theme["colors"]["positive"] == "#2BE38A"  # inherited
    assert theme["motion"]["in"] == {"ease": "power3.out", "dur": 0.4}  # merged, not replaced


def test_an_unknown_theme_is_refused_and_a_path_cannot_escape():
    for name in ("nope", "../buildpc", "..\\red-hud"):
        with pytest.raises(ApiError) as caught:
            buildpc.load_theme(name)
        assert caught.value.status == 422


def test_the_default_theme_colours_become_css_variables():
    css = buildpc.theme_css(buildpc.load_theme())
    assert "--accent:#FF7A1A" in css and "--positive:#2BF5A0" in css  # the default is the orange theme
    assert "--accent:#FF243E" in buildpc.theme_css(buildpc.load_theme("red-hud"))


def test_money_uses_dots_and_the_dong_sign():
    assert buildpc.money(3_400_000) == "3.400.000đ"
    assert buildpc.money(2_700_000) == "2.700.000đ"


def test_a_price_is_sized_to_fit_the_screen_width():
    width = 1080 - 2 * buildpc.SIDE_MARGIN
    size = buildpc.fit_size("3.700.000đ", width, 170)
    assert buildpc.fit_size("3.700.000đ", width, 170) <= 170
    assert buildpc._face(size).getlength("3.700.000đ") <= width
    assert buildpc.fit_size("X" * 80, width, 96) == 28  # too long even at the smallest: the floor, not an overflow loop


def test_the_deal_markup_counts_to_the_exact_price_and_passes_the_app_check():
    markup = buildpc.build_deal(DEAL, buildpc.load_theme(), 3.0)
    assert motion.check_markup(markup) == markup.strip()
    assert "3.700.000đ" in markup  # where the count starts
    assert "this.progress()>=1?2700000" in markup  # where it lands, whatever the rounding
    assert markup.count("class=chip") == 3
    assert "Giá có thể thay đổi" in markup


def test_the_deal_entrance_does_not_slow_down_with_the_scene():
    short = buildpc.build_deal(DEAL, buildpc.load_theme(), 3.0)
    long = buildpc.build_deal(DEAL, buildpc.load_theme(), 9.0)
    # Only the hold stretches, and a hold needs no tween. The always-on layers (grid, glow, specks, camera) are the one
    # thing that follows the scene's length: they run for all of it, so a scene never stands still.
    assert _without_stage(short) == _without_stage(long)
    assert short != long and "backgroundPositionY" in short


def _without_stage(markup: str) -> str:
    kept = [
        line for line in markup.split("\n") if not any(part in line for part in (".l-grid", ".l-glow", ".dust", ".cam"))
    ]
    return "\n".join(kept)


def test_deal_text_is_escaped():
    markup = buildpc.build_deal({**DEAL, "tags": ["<b>x</b>"], "note": "a & b"}, buildpc.load_theme(), 3.0)
    assert "<b>x</b>" not in markup and "&lt;b&gt;" in markup and "a &amp; b" in markup


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"price": 3_700_000}, "thấp hơn"),
        ({"price": "2700000"}, "giá deal"),
        ({"reference": None}, "giá tham khảo"),
        ({"price": True}, "giá deal"),
        ({"saving_text": ""}, "dòng tiết kiệm"),
        ({"tags": ["a"] * 5}, "Tối đa 4"),
        ({"tags": ["x" * 25]}, "dài quá 24"),
    ],
)
def test_a_bad_deal_is_refused_with_what_to_change(change, message):
    assert message in refused(buildpc.build_deal, {**DEAL, **change}, 3.0)


def test_zoom_brings_the_rectangle_to_the_centre_of_the_box():
    assert buildpc.zoom_of(None) == (1.0, 0.0, 0.0)
    scale, tx, ty = buildpc.zoom_of((0.5, 0.0, 0.5, 0.5))
    x, y, w, h = buildpc.BOX
    assert scale == 2.0
    # the rectangle's centre (0.75, 0.25 of the photo) lands on the box's centre
    assert scale * 0.75 * w + tx == pytest.approx(w / 2)
    assert scale * 0.25 * h + ty == pytest.approx(h / 2)


def test_a_small_zoom_area_is_not_magnified_past_three_times():
    assert buildpc.zoom_of((0.4, 0.4, 0.05, 0.05))[0] == 3.0


def test_the_highlight_polygon_cuts_two_opposite_corners():
    assert buildpc._polygon(100, 100) == "polygon(12% 0%,100% 0%,100% 88%,88% 100%,0% 100%,0% 12%)"


def test_the_features_markup_passes_the_app_check_and_follows_the_photo():
    markup = buildpc.build_features(FEATURES, buildpc.load_theme(), 5.0)
    assert motion.check_markup(markup) == markup.strip()
    assert "mix-blend-mode:screen" in markup and "clip-path:polygon(" in markup
    assert "assets/photo.jpg" in markup
    assert markup.count('class="abs hl') == 3  # one div per highlight rectangle
    view = markup.index('class="abs view"')
    assert view < markup.index('class="abs hl') < markup.index("</div></div>", view)  # highlights are inside the view
    assert "4 × DDR4 DIMM".upper() in markup and "TẢN NHIỆT VRM" in markup


def test_each_feature_gets_an_equal_share_of_the_scene():
    markup = buildpc.build_features(FEATURES, buildpc.load_theme(), 5.0)
    assert 'duration:0.5,ease:"power2.inOut"},0.0);' in markup
    assert 'duration:0.5,ease:"power2.inOut"},2.5);' in markup


@pytest.mark.parametrize(
    ("data", "seconds", "message"),
    [
        ({"features": []}, 5.0, "từ 1 đến 5"),
        ({"features": [{"title": "a", "sub": "b"}] * 6}, 9.0, "từ 1 đến 5"),
        (FEATURES, 1.5, "quá ngắn"),
        ({"features": [{"title": "", "sub": "b"}]}, 3.0, "tên tính năng"),
        ({"features": [{"title": "a", "sub": "b", "zoom": [0.8, 0, 0.5, 0.5]}]}, 3.0, "nằm trong ảnh"),
        ({"features": [{"title": "a", "sub": "b", "highlight": [[0, 0, 1]]}]}, 3.0, "4 số"),
    ],
)
def test_bad_features_are_refused_with_what_to_change(data, seconds, message):
    assert message in refused(buildpc.build_features, data, seconds)


EPISODE = {
    "episode": 1,
    "part": "mainboard",
    "product": {"brand": "asus", "name": "b760m-plus", "variant": "wifi d4"},
    "reference_prices": [3_400_000, 3_550_000, 3_700_000],
    "deal": {"price": 2_700_000, "saving_text": "700.000 – 1.000.000đ", "tags": ["HÀNG MỚI"], "note": ""},
    "features": FEATURES["features"],
    "fit_for": ["Build PC mới", "Nâng cấp main"],
    "warning": "Kiểm tra CPU và RAM tương thích",
}
SERIES = {"total": 8, "done": 0, "next": ["cpu?", "ram?"]}


@pytest.mark.parametrize(
    ("price", "said"),
    [
        (2_700_000, "hai củ bảy"),
        (3_000_000, "ba củ"),
        (12_000_000, "12 củ"),
        (3_450_000, "ba củ 450 nghìn"),
        (700_000, "700 nghìn"),
    ],
)
def test_a_price_is_said_the_way_a_narrator_says_it(price, said):
    assert buildpc.spoken_price(price) == said


def test_an_episode_is_trimmed_and_upper_cased():
    episode = buildpc.check_episode(EPISODE)
    assert episode["part"] == "MAINBOARD" and episode["product"]["variant"] == "WIFI D4"
    assert episode["fit_for"] == ["BUILD PC MỚI", "NÂNG CẤP MAIN"]
    assert episode["features"][0]["zoom"] == [0.5, 0.05, 0.45, 0.6]
    assert "series" not in episode  # standalone unless it says it belongs to a series


def test_an_episode_may_belong_to_a_series():
    episode = buildpc.check_episode({**EPISODE, "series": SERIES})
    assert episode["series"] == {"total": 8, "done": 0, "next": ["CPU?", "RAM?"]}


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"episode": 0}, "Số tập"),
        ({"episode": True}, "Số tập"),
        ({"theme": "nope"}, "theme"),
        ({"part": ""}, "tên linh kiện"),
        ({"reference_prices": []}, "giá tham khảo"),
        ({"reference_prices": [1, 2, 3, 4]}, "giá tham khảo"),
        ({"deal": {**EPISODE["deal"], "price": 3_800_000}}, "thấp hơn"),
        ({"features": []}, "tính năng"),
        ({"features": [{"title": "a", "sub": "b", "zoom": [2, 0, 1, 1]}]}, "nằm trong ảnh"),
        ({"series": {"total": 8, "done": 8}}, "Series"),
    ],
)
def test_a_bad_episode_is_refused_with_what_to_change(change, message):
    with pytest.raises(ApiError) as caught:
        buildpc.check_episode({**EPISODE, **change})
    assert caught.value.status == 422 and message in caught.value.message


def test_an_episode_that_is_not_an_object_is_refused():
    with pytest.raises(ApiError):
        buildpc.check_episode(None)


def test_a_standalone_episode_leaves_out_the_series_only_scenes():
    ids = [s["id"] for s in buildpc.scene_plan(buildpc.check_episode(EPISODE))]
    assert ids == ["intro", "question", "title", "product", "refprice", "deal", "features", "fitfor"]


def test_a_series_episode_has_all_ten_scenes_in_order():
    ids = [s["id"] for s in buildpc.scene_plan(buildpc.check_episode({**EPISODE, "series": SERIES}))]
    assert ids == [
        "intro",
        "question",
        "parts",
        "title",
        "product",
        "refprice",
        "deal",
        "features",
        "fitfor",
        "progress",
    ]


def test_the_narration_is_filled_from_the_episode():
    plan = {s["id"]: s for s in buildpc.scene_plan(buildpc.check_episode({**EPISODE, "series": SERIES}))}
    assert plan["deal"]["voice"] == "Nhưng mình săn được giá chỉ hai củ bảy."
    assert plan["deal"]["text"] == "2.700.000đ"
    assert "ba củ bốn" in plan["refprice"]["voice"] and "ba củ bảy" in plan["refprice"]["voice"]
    # The screen shows the exact numbers, only the voice says them the handbook's way.
    assert plan["refprice"]["text"] == "GIÁ THAM KHẢO 3.400.000Đ – 3.700.000Đ"
    assert plan["title"]["text"] == "SĂN SALE BUILD PC · TẬP 01"
    assert plan["progress"]["text"] == "TIẾN ĐỘ 1/8"
    assert all(s["text"] and s["voice"] for s in plan.values())


def test_the_default_topic_names_the_episode_and_the_part():
    assert buildpc.default_topic(buildpc.check_episode(EPISODE)) == "Săn Sale Build PC tập 01: Mainboard"


def test_the_page_state_of_an_episode_video():
    from types import SimpleNamespace

    from reels_api.videos import buildpc_state

    def video(**extra):
        return SimpleNamespace(mode="buildpc", buildpc={"episode": 3, "part": "CPU", **extra})

    assert buildpc_state(SimpleNamespace(mode="slides", buildpc=None)) is None
    assert buildpc_state(video()) == {
        "episode": 3,
        "part": "CPU",
        "building": False,
        "left": 0,
        "error": None,
        "photo_scene_ids": [],  # no scene yet shows a photo
    }
    running = buildpc_state(video(build={"todo": [4, 5]}))
    assert running["building"] is True and running["left"] == 2
    stopped = buildpc_state(video(build={"todo": [5], "error": "features: quá ngắn"}))
    assert stopped["building"] is False and stopped["error"] == "features: quá ngắn"


def test_a_new_episode_uses_the_orange_theme_and_the_red_one_stays_available():
    assert buildpc.check_episode(EPISODE)["theme"] == "orange-hud"
    assert buildpc.check_episode({**EPISODE, "theme": "red-hud"})["theme"] == "red-hud"
    orange, red = buildpc.load_theme("orange-hud"), buildpc.load_theme("red-hud")
    assert orange["colors"]["accent"] != red["colors"]["accent"]
    assert orange["colors"]["bg"] == "#07070A" and red["colors"]["bg"] == "#000000"  # red-hud is untouched
