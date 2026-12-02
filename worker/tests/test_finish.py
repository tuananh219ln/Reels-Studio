"""Words and music over a finished MP4 (reels_render.finish)."""

import hashlib
import json
import subprocess

import pytest

from reels_render.errors import InputError
from reels_render.finish import Overlay, corner, draw_text, finish_mp4
from reels_render.options import RenderOptions


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def source(folder, audio=False, size="540x960"):
    path = folder / "source.mp4"
    inputs = ["-f", "lavfi", "-i", f"color=c=blue:size={size}:rate=10:duration=4"]
    if audio:
        inputs += ["-f", "lavfi", "-i", "sine=frequency=440:duration=4", "-c:a", "aac", "-shortest"]
    ffmpeg(*inputs, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast", path)
    return path


def song(folder):
    path = folder / "song.mp3"
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=880:duration=2", path)
    return path


def streams(path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        check=True,
        capture_output=True,
    ).stdout
    data = json.loads(out)
    found = {one["codec_type"]: one for one in data["streams"]}
    found["seconds"] = float(data["format"]["duration"])
    return found


def picture_hash(path) -> str:
    """The video stream's own packets, to see whether the picture was re-encoded."""
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-c", "copy", "-f", "h264", "-"],
        check=True,
        capture_output=True,
    ).stdout
    return hashlib.sha256(out).hexdigest()


def pixel(path, second: float, x: int, y: int) -> tuple[int, ...]:
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{second}", "-i", str(path), "-frames:v", "1"]
        + ["-vf", f"crop=2:2:{x}:{y}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        check=True,
        capture_output=True,
    ).stdout
    return tuple(out[:3])


def test_music_alone_is_added_to_a_silent_video_without_touching_the_picture(tmp_path):
    video = source(tmp_path)
    done = finish_mp4(video, tmp_path / "out.mp4", tmp_path, [], music=song(tmp_path))
    found = streams(done)
    assert "audio" in found
    assert found["seconds"] == pytest.approx(4, abs=0.2), "a short song loops to the video's length"
    assert picture_hash(done) == picture_hash(video)


def test_music_goes_under_a_videos_own_sound(tmp_path):
    video = source(tmp_path, audio=True)
    done = finish_mp4(video, tmp_path / "out.mp4", tmp_path, [], music=song(tmp_path), music_volume=0.5)
    assert streams(done)["audio"]["codec_name"] == "aac"
    assert picture_hash(done) == picture_hash(video)


def test_text_is_drawn_only_for_its_seconds_at_the_videos_own_size(tmp_path):
    video = source(tmp_path)
    box = draw_text("MUA NGAY")
    done = finish_mp4(video, tmp_path / "out.mp4", tmp_path, [Overlay("Mua ngay", "middle", 1.0, 2.0)])
    found = streams(done)
    assert (found["video"]["width"], found["video"]["height"]) == (540, 960)
    assert "audio" not in found
    # A point just inside the box's left edge, on the half-size video.
    x, y = (1080 - box.width) // 4 + 8, 480
    inside, outside = pixel(done, 1.5, x, y), pixel(done, 3.0, x, y)
    assert inside[0] > 180 and inside[1] > 150 and inside[2] < 90, f"yellow box expected, got {inside}"
    assert outside[2] > 180 and outside[0] < 80, f"the plain blue picture expected, got {outside}"


def test_a_dragged_text_goes_where_it_was_put_and_stays_inside_the_safe_edges():
    options = RenderOptions()
    size, profile = draw_text("MUA NGAY").size, options.profile
    left, top = corner(Overlay("Mua ngay", "top", x=540, y=1000), size, profile)
    assert top == 1000 - size[1] // 2
    far = corner(Overlay("Mua ngay", "top", x=0, y=1920), size, profile)
    assert far == (profile.text_left, profile.subtitle_bottom - size[1])
    assert corner(Overlay("Mua ngay", "top"), size, profile)[1] == profile.text_top_min


def test_a_text_takes_the_videos_title_look():
    box = draw_text("MUA NGAY", RenderOptions(title_text_style="white"))
    assert box.getpixel((box.width // 2, 5))[:3] == (255, 255, 255)


def test_text_that_cannot_be_drawn_is_refused_with_its_reason():
    with pytest.raises(InputError, match="chữ trống"):
        draw_text("   ")
    with pytest.raises(InputError, match="quá dài"):
        draw_text("rất dài " * 80)


def grey_source(folder, level: int):
    path = folder / f"grey{level}.mp4"
    colour = f"0x{level:02x}{level:02x}{level:02x}"
    ffmpeg("-f", "lavfi", "-i", f"color=c={colour}:size=540x960:rate=10:duration=4", "-c:v", "libx264", path)
    return path


def test_effects_alone_re_encode_the_picture_and_leave_the_sound_alone(tmp_path):
    video = source(tmp_path, audio=True)
    options = RenderOptions(color_look="lookbook_warm", grain="light", vignette=True)
    done = finish_mp4(video, tmp_path / "out.mp4", tmp_path, [], options=options)
    found = streams(done)
    assert picture_hash(done) != picture_hash(video)
    assert found["audio"]["codec_name"] == "aac" and found["seconds"] == pytest.approx(4, abs=0.2)


def test_with_no_effects_the_picture_is_still_copied_untouched(tmp_path):
    video = source(tmp_path)
    done = finish_mp4(video, tmp_path / "out.mp4", tmp_path, [], options=RenderOptions(), music=song(tmp_path))
    assert picture_hash(done) == picture_hash(video)


def test_effects_go_on_the_picture_and_not_on_the_text(tmp_path):
    video = source(tmp_path)
    box = draw_text("Mua ngay")
    options = RenderOptions(color_look="vintage_film", vignette=True)
    done = finish_mp4(video, tmp_path / "out.mp4", tmp_path, [Overlay("Mua ngay", "middle", 1.0, 2.0)], options=options)
    x, y = (1080 - box.width) // 4 + 8, 480
    inside = pixel(done, 1.5, x, y)
    # The yellow box keeps its colour: a look that tinted the text as well would pull it away from this.
    assert inside[0] > 180 and inside[1] > 150 and inside[2] < 90, f"yellow box expected, got {inside}"


@pytest.mark.parametrize("level", [70, 190])
def test_auto_brightness_brings_a_dark_and_a_bright_video_toward_the_standard(tmp_path, level):
    from reels_render.grade import clip_yavg

    video = grey_source(tmp_path, level)
    done = finish_mp4(video, tmp_path / "out.mp4", tmp_path, [], options=RenderOptions(auto_brightness=True))
    before, after = clip_yavg("ffmpeg", video, 0, 4), clip_yavg("ffmpeg", done, 0, 4)
    assert abs(after - 125) < abs(before - 125) - 8, (before, after)  # the gamma limits cap how far it goes


def test_a_file_that_cannot_be_measured_renders_as_shot_with_a_warning(tmp_path, monkeypatch):
    from reels_render import finish
    from reels_render.errors import FFmpegError

    def broken(*args):
        raise FFmpegError("không đo được", "")

    monkeypatch.setattr(finish, "clip_yavg", broken)
    warnings: list[str] = []
    video = source(tmp_path)
    done = finish_mp4(
        video,
        tmp_path / "out.mp4",
        tmp_path,
        [],
        options=RenderOptions(auto_brightness=True, grain="light"),
        on_warning=warnings.append,
    )
    assert done.exists() and any("Không đo được độ sáng" in warning for warning in warnings)
