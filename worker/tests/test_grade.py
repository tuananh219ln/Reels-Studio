"""The video's "Hiệu ứng": colour look, brightness fix, normalize, vignette and film grain."""

import pytest
from conftest import extract_frame, make_image, needs_ffmpeg, scene, write_script
from PIL import ImageStat

from reels_render.errors import InputError
from reels_render.grade import COLOR_LOOKS, compute_gamma, effects_filter, has_normalize, photo_yavg
from reels_render.graph import SceneInput, build_ffmpeg_args, build_filter_graph
from reels_render.options import RenderOptions
from reels_render.render import render_video
from reels_render.script import load_script
from reels_render.timeline import build_timeline

BOXES = [(0, 0), (0, 0)]


def test_gamma_brings_a_picture_toward_the_standard_brightness_within_its_limits():
    assert compute_gamma(125) == 1
    assert compute_gamma(80) == 1.4  # dark: lightened, at the ceiling
    assert compute_gamma(170) == 0.8  # bright: darkened, at the floor
    assert 1 < compute_gamma(110) < 1.4
    assert compute_gamma(0) == 1.4 and compute_gamma(255) == 0.8  # no log(0)
    assert compute_gamma(124) == 1  # inside the dead zone


def test_the_chain_is_in_the_fixed_order_and_empty_when_nothing_is_on():
    assert effects_filter("none") is None
    chain = effects_filter("product_true", 1.2, True, True, "medium")
    assert chain.split(",")[0] == "eq=gamma=1.2"
    order = [chain.index(part) for part in ("eq=gamma", "normalize", "eq=saturation", "vignette", "noise")]
    assert order == sorted(order)
    assert effects_filter("none", grain="strong") == "noise=alls=10:allf=t+u"


def test_a_scenes_own_colour_replaces_the_videos_colour_look_only():
    chain = effects_filter("product_true", 1.0, False, True, "off", own_color="hue=s=0")
    assert chain == "hue=s=0,vignette=PI/5"


def test_options_refuse_a_look_that_does_not_exist():
    with pytest.raises(InputError):
        RenderOptions(color_look="sepia")
    with pytest.raises(InputError):
        RenderOptions(grain="heavy")
    with pytest.raises(InputError):
        RenderOptions(vignette="yes")


def test_with_no_effects_the_graph_and_the_encoder_are_the_ones_from_before():
    timeline = build_timeline([2, 2])
    plain = build_filter_graph(BOXES, timeline, None)
    assert build_filter_graph(BOXES, timeline, None, options=RenderOptions(), gammas=[1.0, 1.0]) == plain
    # A gamma measured but "Tự cân sáng" off changes nothing either.
    assert build_filter_graph(BOXES, timeline, None, gammas=[1.3, 1.3]) == plain


def test_effects_grade_the_picture_before_the_text_box_goes_on():
    timeline = build_timeline([2, 2])
    options = RenderOptions(color_look="lookbook_warm", auto_brightness=True, vignette=True, grain="light")
    graph = build_filter_graph(BOXES, timeline, None, options=options, gammas=[1.2, 1.0])
    first = next(chain for chain in graph.split(";") if chain.endswith("[bg0]"))
    assert "eq=gamma=1.2" in first and "vignette=PI/5" in first and "noise=alls=4" in first
    assert first.index("eq=gamma=1.2") < first.index("colorbalance") < first.index("vignette") < first.index("noise")
    second = next(chain for chain in graph.split(";") if chain.endswith("[bg1]"))
    assert "eq=gamma" not in second  # this scene was left alone
    overlay = next(chain for chain in graph.split(";") if chain.endswith("[v0]"))
    assert "noise" not in overlay and "vignette" not in overlay


def test_grain_raises_the_encoder_quality_and_caps_the_rate(tmp_path):
    scenes = [SceneInput(tmp_path / "a.jpg", tmp_path / "t.png", 0, 0)] * 2
    timeline = build_timeline([2, 2])
    plain = build_ffmpeg_args("ffmpeg", scenes, timeline, None, 0.25, tmp_path / "o.mp4")
    grainy = build_ffmpeg_args(
        "ffmpeg", scenes, timeline, None, 0.25, tmp_path / "o.mp4", RenderOptions(grain="medium")
    )
    assert plain[plain.index("-crf") + 1] == "20" and "-maxrate" not in plain
    assert grainy[grainy.index("-crf") + 1] == "18" and grainy[grainy.index("-maxrate") + 1] == "12M"


@needs_ffmpeg
def test_every_look_is_a_filter_chain_ffmpeg_accepts(tmp_path):
    make_image(tmp_path / "a.jpg", (1080, 1920), (120, 120, 120))
    data = {"title": scene("TIÊU ĐỀ", 1), "scenes": [scene("", 1)]}
    for look in COLOR_LOOKS:
        options = RenderOptions(color_look=look, auto_brightness=True, vignette=True, grain="strong")
        render_video(load_script(write_script(tmp_path, data)), tmp_path / f"{look}.mp4", options=options)
        assert (tmp_path / f"{look}.mp4").stat().st_size > 0


@needs_ffmpeg
def test_auto_brightness_pulls_dark_and_bright_scenes_toward_the_same_brightness(tmp_path):
    # Dark and bright photos, as scene images of one video.
    make_image(tmp_path / "dark.jpg", (1080, 1920), (70, 70, 70))
    make_image(tmp_path / "bright.jpg", (1080, 1920), (190, 190, 190))
    data = {
        "title": scene("", 1, image="dark.jpg"),
        "scenes": [scene("", 1, image="bright.jpg")],
    }
    gaps = []
    for on in (False, True):
        output = tmp_path / f"{on}.mp4"
        render_video(load_script(write_script(tmp_path, data)), output, options=RenderOptions(auto_brightness=on))
        dark = ImageStat.Stat(extract_frame(output, 0.2, tmp_path / "d.png").convert("L")).mean[0]
        bright = ImageStat.Stat(extract_frame(output, 1.4, tmp_path / "b.png").convert("L")).mean[0]
        gaps.append(bright - dark)
    assert gaps[1] < gaps[0] - 20


@needs_ffmpeg
def test_normalize_is_known_to_this_ffmpeg_or_skipped_with_a_warning(tmp_path):
    make_image(tmp_path / "a.jpg", (1080, 1920))
    data = {"title": scene("TIÊU ĐỀ", 1), "scenes": [scene("", 1)]}
    warnings: list[str] = []
    render_video(
        load_script(write_script(tmp_path, data)),
        tmp_path / "out.mp4",
        on_warning=warnings.append,
        options=RenderOptions(normalize_scenes=True),
    )
    from reels_render.ffmpeg import find_tools

    assert has_normalize(find_tools().ffmpeg) or any("làm đều sáng" in warning for warning in warnings)


def test_a_photo_is_measured_on_the_scale_ffmpeg_reports(tmp_path):
    make_image(tmp_path / "black.png", (32, 32), (0, 0, 0))
    make_image(tmp_path / "white.png", (32, 32), (255, 255, 255))
    assert photo_yavg(tmp_path / "black.png") == pytest.approx(16)
    assert photo_yavg(tmp_path / "white.png") == pytest.approx(235)
