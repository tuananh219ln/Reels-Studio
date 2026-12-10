"""A short clip for a feature scene (docs/decisions/2026-12-09-feature-clips.md): cut to 2–4 seconds by the server and kept with the
video like a picture. These tests need FFmpeg but no database: the video is a stand-in with the one field the code touches."""

import subprocess
from types import SimpleNamespace

import pytest
from conftest import needs_ffmpeg
from test_sansale import REVIEW_READY

from reels_api import clips, sansale, sansale_photos, sansale_render
from reels_api.errors import ApiError
from reels_api.storage import DirectoryStorage


@pytest.fixture
def sample(tmp_path) -> bytes:
    """A 6 s 640x480 MP4 with sound, as a member's phone might make."""
    target = tmp_path / "sample.mp4"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=640x480:rate=30:duration=6",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=6", "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(target),
        ],
        check=True,
    )  # fmt: skip
    return target.read_bytes()


def new_video() -> SimpleNamespace:
    return SimpleNamespace(id=7, sansale={"episode": {}, "photos": {}})


@needs_ffmpeg
def test_a_clip_is_cut_to_the_chosen_range_without_sound_and_listed_with_its_length(sample, tmp_path):
    storage, video = DirectoryStorage(tmp_path / "storage"), new_video()
    added = sansale_photos.add_clip(None, storage, video, 1, sample, 1.0, 3.0)
    assert (added["kind"], added["seconds"], added["transparent"]) == ("video", 3.0, False)
    assert (added["width"], added["height"]) == (768, 576)  # the short side is raised to the scene clips minimum
    item = video.sansale["photos"][str(added["media_id"])]
    assert item["file"].endswith(".mp4") and sansale_photos.media_type(item["file"]) == "video/mp4"
    checked = clips.check_clip(storage.path(item["file"]))  # a stored clip passes the scene-clip check
    assert 2.5 <= checked.seconds <= 3.5
    streams = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(storage.path(item["file"]))],
        capture_output=True, text=True, check=True,
    ).stdout.split()  # fmt: skip
    assert streams == ["video"]  # no sound: the voice and the music are the video's
    again = sansale_photos.add_clip(None, storage, video, 1, sample, 1.0, 3.0)
    assert again["media_id"] == added["media_id"] and len(video.sansale["photos"]) == 1  # the same range once


@needs_ffmpeg
@pytest.mark.parametrize(
    ("start", "seconds", "said"),
    [(0, 1.5, "từ 2 đến 4 giây"), (0, 4.5, "từ 2 đến 4 giây"), (-1, 3, "không được âm"), (5, 3, "vượt quá")],
)
def test_a_range_that_is_too_short_too_long_negative_or_past_the_end_is_refused(sample, tmp_path, start, seconds, said):
    with pytest.raises(ApiError) as caught:
        sansale_photos.add_clip(None, DirectoryStorage(tmp_path / "storage"), new_video(), 1, sample, start, seconds)
    assert caught.value.status == 422 and said in caught.value.message


def test_a_file_that_is_not_a_clip_is_refused(tmp_path):
    with pytest.raises(ApiError, match="không phải clip"):
        sansale_photos.add_clip(None, DirectoryStorage(tmp_path / "storage"), new_video(), 1, b"hello" * 10, 0, 3)


def test_the_product_scene_takes_no_clip_but_a_feature_may():
    photos = {"1": {"kind": "video"}, "2": {"kind": "image"}}
    sansale_photos.ensure_known({"photos": photos}, {"photo_media": 2, "features": [{"photo_media": 1}]})
    with pytest.raises(ApiError, match="chỉ nhận ảnh"):
        sansale_photos.ensure_known({"photos": photos}, {"photo_media": 1})


def test_the_render_tells_the_template_a_feature_is_a_clip_with_its_length():
    episode = sansale.check_episode(REVIEW_READY, "sansale-review")
    video = SimpleNamespace(id=3, sansale={"episode": episode})
    own = {"1": {"file": "clip-3-1.mp4", "transparent": False, "aspect": 1.3333, "video": True, "videoSeconds": 3.0}}
    feature = sansale_render.props_of(video, None, own=own)["ep"]["features"][0]
    assert feature["photo"] == "clip-3-1.mp4" and feature["video"] is True and feature["videoSeconds"] == 3.0
