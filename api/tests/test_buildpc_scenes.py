"""The ten scenes of the "Săn Sale Build PC" video (buildpc_scenes.py): each one's markup passes the app's check, is
deterministic, shows the episode's data, and the template's sounds are real presets inside the scene."""

import re

import pytest
from test_buildpc import EPISODE, SERIES

from reels_api import buildpc, buildpc_scenes, motion
from reels_api.errors import ApiError
from reels_render.sounds import SOUNDS

EP = buildpc.check_episode({**EPISODE, "series": SERIES})
IDS = [s["id"] for s in buildpc.scene_plan(EP)]


def test_every_scene_of_the_plan_has_a_builder():
    # "wrapup" is the closing scene of the last part of a series with a board (test_buildpc_board.py).
    assert set(IDS) | {"wrapup"} == set(buildpc_scenes.BUILDERS)


@pytest.mark.parametrize("scene_id", IDS)
def test_a_scene_passes_the_app_check_and_is_deterministic(scene_id):
    markup = buildpc_scenes.build(scene_id, EP, 4.0)
    assert motion.check_markup(markup) == markup.strip()
    assert markup == buildpc_scenes.build(scene_id, EP, 4.0)  # the same episode, the same frames
    assert f'id="bp{scene_id}"' in markup and "§" not in markup


@pytest.mark.parametrize("scene_id", [i for i in IDS if i not in ("deal", "features")])
def test_a_scene_entrance_does_not_slow_down_with_the_scene(scene_id):
    short, long = buildpc_scenes.build(scene_id, EP, 3.0), buildpc_scenes.build(scene_id, EP, 9.0)
    entrance = lambda m: m.replace(str(3.0), "").replace(str(9.0), "")  # noqa: E731  (only the hold may differ)
    assert len(entrance(short)) > 100 and entrance(short).count("tl.") == entrance(long).count("tl.")


@pytest.mark.parametrize("scene_id", IDS)
def test_every_scene_has_the_four_background_layers_and_the_motion_that_never_stops(scene_id):
    markup = buildpc_scenes.build(scene_id, EP, 4.0)
    for layer in ("l-grid", "l-glow", "l-shade", "l-grain"):
        assert f'class="layer {layer}"' in markup
    assert markup.count('class="dust"') == buildpc.DUST and markup.count('<i class="dust"') == buildpc.DUST
    assert "--bg:#07070A" in markup and "background:var(--bg)" in markup
    # grid drift 15 px/s, the floor glow breathing 28% to 40%, specks rising, the camera pushing in 1.00 to 1.06, all for the 4 s
    assert f'backgroundPositionY:"{15 * 4}px",duration:4' in markup
    assert "opacity:0.28" in markup and "opacity:0.4" in markup
    assert f"#bp{scene_id} .dust" in markup and 'scale:1.06,duration:4,ease:"none"' in markup
    assert len(markup) < motion.MAX_MARKUP


def test_the_background_follows_the_scene_length_and_the_specks_stay_put():
    short, long = buildpc_scenes.build("intro", EP, 2.0), buildpc_scenes.build("intro", EP, 6.0)
    assert 'backgroundPositionY:"30px",duration:2' in short and 'backgroundPositionY:"90px",duration:6' in long
    assert buildpc.stage_layers("intro") == buildpc.stage_layers("intro")  # a seeded generator, never Math.random
    assert buildpc.stage_layers("intro") != buildpc.stage_layers("title")
    assert buildpc._grain() == buildpc._grain() and buildpc._grain().startswith("data:image/png;base64,")


def test_the_product_scene_stands_on_a_hologram_base_floats_and_has_the_brand_behind_it():
    markup = buildpc_scenes.build("product", EP, 6.0)
    assert 'class="abs holo"' in markup and '<i class="r1"></i><i class="r2"></i>' in markup
    assert "perspective(900px) rotateX(80deg)" in markup and ".ring" not in markup
    # The tilt is CSS on the wrapper that no tween touches (GSAP would rewrite it); the rings turn against each other at 20 degrees a second.
    assert 'tl.from("#bpproduct .holo i"' in markup and 'tl.from("#bpproduct .holo"' not in markup
    assert (
        'tl.to("#bpproduct .holo .r1",{rotation:120' in markup
        and 'tl.to("#bpproduct .holo .r2",{rotation:-120' in markup
    )
    assert (
        'class="abs wm"' in markup and ">ASUS<" in markup
    )  # the brand of the episode, big and faint behind the product
    assert "y:-6" in markup and "rotation:2.5" in markup and "rotation:-2.5" in markup  # floats 6 px, sways 2.5 degrees
    assert markup == buildpc_scenes.build("product", EP, 6.0)


def test_the_scenes_show_the_episode_data():
    shown = {i: buildpc_scenes.build(i, EP, 4.0) for i in IDS}
    assert "B760M-PLUS" in shown["product"] and "WIFI D4" in shown["product"]
    assert shown["refprice"].count('class="abs big pr"') == 3 and "3.700.000đ" in shown["refprice"]
    assert "TẬP 02 SĂN GÌ?" in shown["progress"] and "1/8 LINH KIỆN" in shown["progress"]
    assert "EPISODE 01" in shown["title"] and "TIẾN ĐỘ BUILD PC 0/8" in shown["title"]
    assert shown["parts"].count('class="card') == 8
    assert "BUILD PC MỚI" in shown["fitfor"] and "KIỂM TRA CPU VÀ RAM" in shown["fitfor"]


def test_a_standalone_title_has_no_progress_bar():
    alone = buildpc.check_episode(EPISODE)
    assert "TIẾN ĐỘ" not in buildpc_scenes.build("title", alone, 4.0)


def test_the_scenes_that_need_the_series_cannot_be_built_without_it():
    alone = buildpc.check_episode(EPISODE)
    for scene_id in ("parts", "progress"):
        with pytest.raises(KeyError):
            buildpc_scenes.build(scene_id, alone, 4.0)


def test_typed_text_cannot_close_the_script_tag():
    episode = buildpc.check_episode({**EPISODE, "warning": "a</script><b>"})
    markup = buildpc_scenes.build("fitfor", episode, 4.0)
    assert "</script><b>" not in markup and "\u003c/script>" in markup
    assert motion.check_markup(markup)


def test_an_unknown_scene_is_refused():
    with pytest.raises(ApiError) as caught:
        buildpc_scenes.build("nope", EP, 4.0)
    assert caught.value.status == 422


def test_a_scene_that_shows_the_product_says_so():
    assert set(buildpc_scenes.NEEDS_PHOTO) == {"product", "features", "fitfor"}
    for scene_id in IDS:
        assert ("assets/photo.jpg" in buildpc_scenes.build(scene_id, EP, 4.0)) == (
            scene_id in buildpc_scenes.NEEDS_PHOTO
        )


@pytest.mark.parametrize("scene_id", IDS)
def test_the_sounds_are_real_presets_inside_the_scene(scene_id):
    sounds = buildpc_scenes.sfx(scene_id, EP, 4.0)
    assert sounds, scene_id
    assert all(name in SOUNDS and 0 <= at < 3.9 for name, at in sounds)
    assert buildpc_scenes.sfx(scene_id, EP, 0.05) == []  # nothing that would start in a scene's last tenth


def test_each_feature_has_its_own_click():
    clicks = buildpc_scenes.sfx("features", EP, 5.0)
    assert len(clicks) == len(EP["features"]) and clicks[0][1] < clicks[1][1]


# --- The photo the scenes show: its own file name, and a rim light when it is cut out ---


def _photo_scene(tmp_path, name, mode):
    """A scene whose photo is the file `name` (of colour `mode`) in a fresh storage folder."""
    from types import SimpleNamespace

    from PIL import Image

    from reels_api.storage import DirectoryStorage

    (tmp_path / "v1").mkdir(parents=True)
    Image.new(mode, (40, 40), (255, 0, 0, 0) if mode == "RGBA" else (255, 0, 0)).save(tmp_path / "v1" / name)
    return DirectoryStorage(tmp_path), SimpleNamespace(image_key=f"v1/{name}", motion=None)


@pytest.mark.parametrize("scene_id", buildpc_scenes.NEEDS_PHOTO)
def test_a_scene_shows_the_photo_under_the_name_the_render_gives_it(scene_id):
    # The render copies the scene's photo as assets/photo.<its own extension>, so a pasted PNG is assets/photo.png.
    assert "url(assets/photo.jpg)" in buildpc_scenes.build(scene_id, EP, 4.0)
    markup = buildpc_scenes.build(scene_id, EP, 4.0, photo="photo.png")
    assert "url(assets/photo.png)" in markup and "photo.jpg" not in markup
    assert motion.check_markup(markup) == markup.strip()


def test_the_photo_of_a_scene_is_named_after_its_file_and_a_transparent_one_is_a_cut_out(tmp_path):
    from reels_api import buildpc_jobs

    storage, scene = _photo_scene(tmp_path / "a", "cut.png", "RGBA")
    assert buildpc_jobs.photo_info(scene, storage) == ("photo.png", True)  # transparent: a cut-out
    storage, scene = _photo_scene(tmp_path / "b", "flat.png", "RGB")
    assert buildpc_jobs.photo_info(scene, storage) == ("photo.png", False)  # a PNG without transparency is no cut-out
    storage, scene = _photo_scene(tmp_path / "c", "shot.jpg", "RGB")
    assert buildpc_jobs.photo_info(scene, storage) == ("photo.jpg", False)
    scene.image_key = None  # no photo yet: the scenes keep their default name
    assert buildpc_jobs.photo_info(scene, storage) == ("photo.jpg", False)


def test_only_a_cut_out_product_gets_the_rim_light():
    plain = buildpc_scenes.build("product", EP, 4.0)
    cut = buildpc_scenes.build("product", EP, 4.0, photo="photo.png", cutout=True)
    assert 'class="bp rim"' in cut and ".rim .ph{filter:drop-shadow(0 0 40px rgba(255,122,26,.35))}" in cut
    assert 'class="bp rim"' not in plain and "drop-shadow(0 0 40px" not in plain


# --- The graphic draws its own words: no on-screen text over it; and the Bungee display font ---


def test_a_build_pc_video_draws_no_scene_text_over_its_graphics_and_warns_about_none():
    from types import SimpleNamespace

    from reels_api import videos

    scene = SimpleNamespace(text="GIÁ THAM KHẢO 3.118.000Đ", is_title=False)
    assert videos.drawn_text(SimpleNamespace(buildpc={"scenes": []}), scene) == ""  # the scene's graphic says it
    assert videos.drawn_text(SimpleNamespace(buildpc=None), scene) == scene.text  # any other video draws it
    assert videos.tier_warnings(SimpleNamespace(buildpc={"scenes": []}), None, [scene, scene]) == []


def test_the_motion_page_loads_bungee_next_to_be_vietnam_pro():
    page = motion.composition("<div></div>", 3.0, None)
    assert 'font-family: "Bungee"' in page and "Bungee-Regular.ttf" in page and 'font-family: "Be Vietnam Pro"' in page


def test_the_orange_theme_sets_its_display_text_in_bungee_and_red_hud_keeps_the_old_look():
    orange = buildpc.theme_css(buildpc.load_theme("orange-hud"))
    red = buildpc.theme_css(buildpc.load_theme("red-hud"))
    assert '--display:"Bungee","Be Vietnam Pro",sans-serif' in orange and "--dw:400" in orange  # Bungee has one weight
    assert '--display:"Be Vietnam Pro",sans-serif' in red and "--dw:900" in red
    big = buildpc_scenes.build("question", EP, 4.0)
    assert "font-family:var(--display)" in big and "font-weight:var(--dw)" in big


def test_the_size_of_a_display_text_is_measured_in_the_font_it_is_drawn_in():
    text = "GIÁ THAM KHẢO"
    bungee = buildpc.fit_size(text, 900, 200, font="bungee")
    plain = buildpc.fit_size(text, 900, 200, font="be_vietnam")
    assert bungee != plain  # the two fonts have different widths, so each needs its own measure
    assert buildpc._face(bungee, "bungee").getlength(text) <= 900 < buildpc._face(bungee + 2, "bungee").getlength(text)
    # a scene of the orange theme (Bungee) is sized by Bungee's width, a red-hud one by Be Vietnam Pro's
    size = lambda m: int(re.search(r"font-size:(\d+)px;line-height:1.1", m).group(1))  # noqa: E731
    wide = buildpc_scenes.WIDE
    assert size(buildpc_scenes.build("question", EP, 4.0)) == buildpc.fit_size("MUA CẢ BỘ?", wide, 130, font="bungee")
    red = buildpc_scenes.build("question", {**EP, "theme": "red-hud"}, 4.0)
    assert size(red) == buildpc.fit_size("MUA CẢ BỘ?", wide, 130, font="be_vietnam")


def test_the_page_is_told_which_scenes_of_a_build_pc_video_need_a_photo():
    from types import SimpleNamespace

    from reels_api import videos

    scenes = [{"scene_id": 10 + i, "id": scene_id} for i, scene_id in enumerate(IDS)]
    video = SimpleNamespace(mode="buildpc", buildpc={"episode": 1, "part": "MAINBOARD", "scenes": scenes})
    state = videos.buildpc_state(video)
    needing = {s["id"] for s in scenes if s["scene_id"] in state["photo_scene_ids"]}
    assert needing == set(buildpc_scenes.NEEDS_PHOTO)  # the graphic-only scenes (price, board, intro...) need no photo
    assert videos.buildpc_state(SimpleNamespace(mode="slides", buildpc=None)) is None


def test_the_reference_prices_are_cards_that_stack_up_and_are_then_struck_through():
    markup = buildpc_scenes.build("refprice", EP, 4.0)
    cards = len(EP["reference_prices"])
    assert markup.count('class="abs pcard"') == cards and markup.count('class="abs big pr"') == cards
    assert markup.count('class="abs strike"') == 1  # one line across the stack, drawn once the cards are in
    assert 'tl.from("#bprefprice .pcard,#bprefprice .pr"' in markup and 'tl.fromTo("#bprefprice .strike"' in markup
    assert motion.check_markup(markup) == markup.strip() and markup == buildpc_scenes.build("refprice", EP, 4.0)


def test_the_orange_theme_sets_its_big_text_in_the_neon_game_look():
    orange = buildpc.theme_css(buildpc.load_theme("orange-hud"))
    red = buildpc.theme_css(buildpc.load_theme("red-hud"))
    # White Bungee with a dark outline (a ring of hard shadows) and a cyan glow; the marked words are mint, as in "Neon game".
    assert (
        "--key:#5EF2D0" in orange and "--dtext:" in orange and "#0B1E2B" in orange and "rgba(63,224,255,.55)" in orange
    )
    assert (
        "--dtext:none" in red and "--key:#FF243E" in red
    )  # red-hud keeps its look: no outline, the accent marks words
    title = buildpc_scenes.build("title", EP, 4.0)
    assert "color:var(--key)" in title and "text-shadow:var(--dtext)" in title  # "SĂN SALE" is a marked word
    assert "color:var(--accent)" not in re.findall(r'class="abs big[^>]*>', title)[0]  # no big text is orange any more
