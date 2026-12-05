"""The team's "Hiệu ứng" styles, and a video's colour look, brightness fix, grain and vignette."""

import pytest
from conftest import login, make_user, make_video

from reels_api import render_nodes, video_options
from reels_api.models import Video

URL = "/api/settings/effect-presets"
WARM = {"name": "Áo dài – Hồ Gươm", "color_look": "lookbook_warm", "auto_brightness": True, "grain": "light"}
EFFECTS = {"color_look": "lookbook_warm", "auto_brightness": True, "grain": "medium", "vignette": True}


@pytest.fixture
def me(db):
    return make_user(db)


@pytest.fixture
def an(client, me):
    login(client)
    return client


def test_members_save_and_delete_the_teams_effect_styles(an):
    assert an.get(URL).json() == []
    created = an.post(URL, json=WARM).json()
    assert created["color_look"] == "lookbook_warm" and created["normalize_scenes"] is False
    assert created["vignette"] is False and created["grain"] == "light"
    assert [preset["name"] for preset in an.get(URL).json()] == ["Áo dài – Hồ Gươm"]
    assert an.delete(f"{URL}/{created['id']}").status_code == 200
    assert an.delete(f"{URL}/{created['id']}").status_code == 404
    assert an.get(URL).json() == []


def test_an_effect_style_needs_a_name_of_its_own_and_a_look_that_exists(an):
    an.post(URL, json=WARM)
    for body, message in (
        (WARM | {"name": "  "}, "Cần đặt tên"),
        (WARM | {"name": "ÁO DÀI – hồ gươm"}, "Đã có kiểu tên"),
        (WARM | {"name": "x" * 41}, "Tên kiểu tối đa 40"),
        (WARM | {"name": "B", "color_look": "sepia"}, "Mẫu màu"),
        (WARM | {"name": "B", "grain": "heavy"}, "Mức hạt phim"),
    ):
        refused = an.post(URL, json=body)
        assert refused.status_code == 422 and refused.json()["message"].startswith(message), body


def test_a_video_takes_the_effects_and_keeps_them_when_the_style_goes(an, db, me, storage):
    video = make_video(db, storage, me)
    style = an.post(URL, json=WARM).json()
    copied = {name: style[name] for name in video_options.EFFECT_FIELDS}
    an.patch(f"/api/videos/{video.id}", json={"options": copied})
    an.delete(f"{URL}/{style['id']}")
    db.refresh(video)
    options = video_options.render_options(video)
    assert (options.color_look, options.auto_brightness, options.grain) == ("lookbook_warm", True, "light")


def test_a_video_refuses_an_effect_that_does_not_exist(an, db, me, storage):
    video = make_video(db, storage, me)
    for options in ({"color_look": "sepia"}, {"grain": "heavy"}, {"vignette": "yes"}):
        assert an.patch(f"/api/videos/{video.id}", json={"options": options}).status_code == 422


def test_effects_off_leave_the_fingerprint_and_the_render_options_as_they_were():
    video = Video(options={"text_style": "dark"})  # saved before "Hiệu ứng" existed
    signature = video_options.look_signature(video)
    assert signature["text_style"] == "dark" and not set(video_options.EFFECT_FIELDS) & set(signature)
    sent = render_nodes.options_dict(video_options.render_options(video))
    assert not {"color_look", "auto_brightness", "normalize_scenes", "grain", "vignette"} & set(sent)


def test_effects_on_change_the_fingerprint_and_are_sent_to_the_render_machine():
    video = Video(options=EFFECTS)
    signature = video_options.look_signature(video)
    assert {name: signature[name] for name in EFFECTS} == EFFECTS
    assert "normalize_scenes" not in signature  # still off
    sent = render_nodes.options_dict(video_options.render_options(video))
    assert (sent["color_look"], sent["auto_brightness"], sent["grain"], sent["vignette"]) == (
        "lookbook_warm",
        True,
        "medium",
        True,
    )
    assert "normalize_scenes" not in sent


def test_an_upload_videos_fingerprint_changes_only_when_effects_are_on():
    from reels_api.videos import upload_edits

    plain = Video(mode="upload", options={}, source_mp4={"sha256": "abc"})
    assert upload_edits(plain) == {}  # exported before "Hiệu ứng" existed: still current
    graded = Video(mode="upload", options=EFFECTS, source_mp4={"sha256": "abc"})
    assert upload_edits(graded) == {"effects": ["lookbook_warm", True, False, "medium", True]}
