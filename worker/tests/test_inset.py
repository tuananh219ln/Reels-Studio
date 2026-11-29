"""The full-width "Ảnh chèn": under the scene's text, with the same margin above and below, cut or shrunk to fit."""

import pytest
from conftest import extract_frame, make_image, needs_ffmpeg, scene, write_script
from PIL import Image

from reels_render.errors import InputError
from reels_render.inset import CROPPED, SHRUNK, WHOLE, plan_inset
from reels_render.layers import HALF, HALF_RADIUS, Layer, render_layer
from reels_render.options import RenderOptions
from reels_render.render import render_video
from reels_render.script import load_script

TEXT_BOTTOM = 668  # the spec's example: scene 1 of "Lá hẹ ăn đúng"


@pytest.mark.parametrize(
    ("photo", "gap", "box", "case", "size", "top"),
    [
        ((1080, 1080), 86, 1080, WHOLE, (1080, 1080), 754),
        ((1600, 1200), 86, 1080, WHOLE, (1080, 810), 889),
        ((1080, 1350), 86, 1080, CROPPED, (1080, 1080), 754),
        ((1080, 1920), 86, 1080, SHRUNK, (608, 1080), 754),
        ((1080, 1080), 160, 932, CROPPED, (1080, 932), 828),
    ],
    ids=["square", "4:3", "4:5", "9:16", "square, wider margin"],
)
def test_the_specs_examples(photo, gap, box, case, size, top):
    plan = plan_inset(*photo, TEXT_BOTTOM, gap=gap)
    assert (plan.box_height, plan.case, (plan.width, plan.height), plan.top) == (box, case, size, top)
    assert plan.left == (1080 - size[0]) // 2 and not plan.tight


def test_the_margin_above_equals_the_one_below_wherever_the_text_ends():
    for text_bottom in (400, 668, 801, 950):
        plan = plan_inset(1600, 1200, text_bottom)
        above, below = plan.top - text_bottom, 1920 - plan.top - plan.height
        assert abs(above - below) <= 1 and above >= 86


@pytest.mark.parametrize(("percent", "top"), [(None, 135), (0, 0), (50, 135), (100, 270)])
def test_the_cut_slides_down_the_photo_from_the_top_to_the_bottom(percent, top):
    plan = plan_inset(1080, 1350, TEXT_BOTTOM, crop_pct=percent)
    assert plan.crop == (0, top, 1080, top + 1080)


def test_only_a_fifth_of_the_photo_may_be_cut_off():
    # 1080 × 1350 loses exactly 20% in a 1080-px box; one row taller loses more, and is shrunk whole instead.
    assert plan_inset(1080, 1350, TEXT_BOTTOM).case == CROPPED
    taller = plan_inset(1080, 1360, TEXT_BOTTOM)
    assert (taller.case, taller.height, taller.crop) == (SHRUNK, 1080, (0, 0, 1080, 1360))


def test_no_crop_shrinks_every_photo_too_tall_for_the_room():
    plan = plan_inset(1080, 1350, TEXT_BOTTOM, fit="no_crop")
    assert (plan.case, plan.width, plan.height, plan.crop) == (SHRUNK, 864, 1080, (0, 0, 1080, 1350))


def test_a_smaller_size_narrows_the_photo_and_keeps_it_centred():
    plan = plan_inset(1600, 1200, TEXT_BOTTOM, width_pct=50)
    assert (plan.case, plan.width, plan.height, plan.left) == (WHOLE, 540, 405, 270)


def test_a_place_set_by_hand_stays_whatever_the_text_does():
    plans = [plan_inset(1080, 1350, bottom, top=754) for bottom in (300, TEXT_BOTTOM, 1000)]
    assert {(plan.top, plan.width, plan.height) for plan in plans} == {(754, 1080, 1080)}
    # At the place it had on its own, setting it by hand leaves the picture as it was.
    by_hand, own = plan_inset(1600, 1200, TEXT_BOTTOM, top=889), plan_inset(1600, 1200, TEXT_BOTTOM)
    assert (by_hand.left, by_hand.top, by_hand.crop) == (own.left, own.top, own.crop)


def test_a_place_set_by_hand_never_leaves_the_frame():
    low = plan_inset(1600, 1200, TEXT_BOTTOM, top=1900)
    assert low.top + low.height == 1920 and low.tight


def test_with_no_room_under_the_text_the_photo_keeps_a_smallest_size_inside_the_frame():
    plan = plan_inset(1080, 1080, 1800)
    assert plan.tight and plan.box_height == 320 and plan.top + plan.height <= 1920


def test_without_text_the_photo_is_centred_in_the_frame():
    plan = plan_inset(1600, 1200, 0)
    assert plan.top == (1920 - 810) // 2


def test_a_photo_enlarged_more_than_twice_says_so():
    assert plan_inset(500, 500, TEXT_BOTTOM).enlarged == pytest.approx(2.16)
    assert plan_inset(1080, 1080, TEXT_BOTTOM).enlarged == 1


def inset_layer(photo, **values) -> Layer:
    return Layer(kind="photo", style=HALF, image=photo, inset_layout="auto", **values)


def test_a_full_width_inset_has_square_corners_and_a_narrower_one_rounded(tmp_path):
    photo = make_image(tmp_path / "photo.jpg", (1600, 1200), (40, 160, 60))
    full = render_layer(inset_layer(photo), text_bottom=TEXT_BOTTOM)
    assert full.size == (1080, 810) and full.getpixel((0, 0))[3] == 255
    narrow = render_layer(inset_layer(photo, inset_width_pct=60), text_bottom=TEXT_BOTTOM)
    assert narrow.size == (648, 486)
    assert narrow.getpixel((0, 0))[3] == 0 and narrow.getpixel((HALF_RADIUS, HALF_RADIUS))[3] == 255


def test_the_cut_picture_shows_the_part_chosen(tmp_path):
    # Red above, blue below, 4:5: cut at the top it is all red there, at the bottom all blue.
    photo = Image.new("RGB", (1080, 1350), (220, 30, 30))
    photo.paste((30, 30, 220), (0, 1080, 1080, 1350))
    photo.save(tmp_path / "tall.png")
    at_top = render_layer(inset_layer(tmp_path / "tall.png", inset_crop_pct=0), text_bottom=TEXT_BOTTOM)
    at_bottom = render_layer(inset_layer(tmp_path / "tall.png", inset_crop_pct=100), text_bottom=TEXT_BOTTOM)
    assert at_top.getpixel((540, 1075))[:3] == (220, 30, 30)
    assert at_bottom.getpixel((540, 1075))[:3] == (30, 30, 220)


def content(tmp_path, scenes_layers: list[dict]) -> dict:
    make_image(tmp_path / "a.jpg", (1080, 1920), (40, 80, 200))
    make_image(tmp_path / "p.jpg", (1600, 1200), (230, 40, 40))
    scenes = [scene("MÓN", 1, layers=layers) for layers in scenes_layers]
    return {"title": scene("TIÊU ĐỀ", 1), "scenes": scenes}


def test_the_script_takes_the_layouts_values(tmp_path):
    photo = {"kind": "photo", "style": "half", "image": "p.jpg", "inset_layout": "manual", "inset_top_px": 700}
    photo |= {"inset_width_pct": 80, "inset_gap_px": 40, "inset_fit": "no_crop", "inset_crop_pct": 25}
    (layer,) = load_script(write_script(tmp_path, content(tmp_path, [[photo]]))).scenes[0].layers
    assert layer.placed
    assert (layer.inset_layout, layer.inset_top_px, layer.inset_width_pct) == ("manual", 700, 80)
    assert (layer.inset_gap_px, layer.inset_fit, layer.inset_crop_pct) == (40, "no_crop", 25)


@pytest.mark.parametrize(
    "bad",
    [
        {"inset_layout": "free"},
        {"inset_layout": "auto", "inset_width_pct": 20},
        {"inset_layout": "auto", "inset_gap_px": 301},
        {"inset_layout": "auto", "inset_fit": "stretch"},
        {"inset_layout": "auto", "inset_crop_pct": 101},
        {"inset_layout": "manual"},
    ],
)
def test_the_script_refuses_a_bad_layout(tmp_path, bad):
    photo = {"kind": "photo", "style": "half", "image": "p.jpg"} | bad
    with pytest.raises(InputError):
        load_script(write_script(tmp_path, content(tmp_path, [[photo]])))


@needs_ffmpeg
def test_the_mp4_puts_it_under_the_text_and_leaves_the_last_scenes_as_before(tmp_path):
    photo = {"kind": "photo", "style": "half", "image": "p.jpg", "inset_layout": "auto", "y": 1613, "seconds": 60}
    data = content(tmp_path, [[photo], [photo]])
    options = RenderOptions(backdrop=True, motion="static", inset_layout=True)
    output = render_video(load_script(write_script(tmp_path, data)), tmp_path / "out.mp4", options=options)
    first = extract_frame(output, 1.5, tmp_path / "first.png")
    last = extract_frame(output, 2.6, tmp_path / "last.png")

    def red(frame, x, y):
        pixel = frame.getpixel((x, y))
        return pixel[0] > 180 and pixel[2] < 100

    # The first scene: edge to edge (1080 × 810), under the text.
    assert red(first, 6, 1300) and red(first, 1073, 1300)
    column = [y for y in range(1920) if red(first, 6, y)]
    assert abs((column[-1] - column[0] + 1) - 810) <= 2
    assert column[0] - 86 > 290, "it starts below the text, which starts at 290"
    # The last scene (the call to action) keeps the square flush with the bottom edge.
    assert not red(last, 6, 1600) and red(last, 540, 1600)


@needs_ffmpeg
def test_the_mp4_puts_it_on_the_very_pixel_even_an_odd_one(tmp_path):
    # FFmpeg lays pictures on even pixels of a 4:2:0 frame: a pixel's difference would make the margins unequal.
    make_image(tmp_path / "a.jpg", (1080, 1920), (0, 0, 0))
    make_image(tmp_path / "p.jpg", (1600, 1200), (255, 255, 255))
    photo = {"kind": "photo", "style": "half", "image": "p.jpg", "seconds": 60}
    photo |= {"inset_layout": "manual", "inset_top_px": 701}
    data = {"title": scene("", 1), "scenes": [scene("", 1, layers=[photo]), scene("", 1)]}
    options = RenderOptions(backdrop=True, motion="static", inset_layout=True)
    output = render_video(load_script(write_script(tmp_path, data)), tmp_path / "out.mp4", options=options)
    frame = extract_frame(output, 1.5, tmp_path / "frame.png")
    bright = [y for y in range(1920) if frame.getpixel((540, y))[1] > 128]
    assert (bright[0], bright[-1]) == (701, 701 + 810 - 1)
