"""The full-width "Ảnh chèn" in the app: new ones go under the text on every content scene, older ones stay square."""

import io

import pytest
from conftest import login, make_user, make_video, photo_bytes
from PIL import Image
from sqlalchemy import select
from test_mcp import call, grant, mcp_client  # noqa: F401  (mcp_client is a fixture)
from test_text_position import scene_json
from test_voice import render
from worker_helpers import add_user, committed  # noqa: F401  (fixture)

from reels_api import jobs
from reels_api.models import SceneLayer, Video
from reels_api.storage import DirectoryStorage
from reels_api.videos import render_signature, split_scenes

RED = (220, 40, 40)
BLUE = (30, 60, 200)


@pytest.fixture
def me(db):
    return make_user(db)


@pytest.fixture
def an(client, me):
    login(client)
    return client


def backdrop_video(db, storage, user, scene_count=3):
    video = make_video(db, storage, user, scene_count=scene_count, scene_text="Hẹ nấu *đậu phụ*")
    video.mode = "single"
    db.commit()
    return video


def upload(an, scene_id: int, size=(1600, 1200), color=RED):
    files = {"file": ("anh.jpg", photo_bytes(color, size=size), "image/jpeg")}
    response = an.post("/api/layers/half-photo/upload", data={"scene_id": str(scene_id)}, files=files)
    assert response.status_code == 201, response.json()
    return response.json()


def only_layer(payload: dict, scene_id: int) -> dict:
    (layer,) = scene_json(payload, scene_id)["layers"]
    return layer


def test_a_new_inset_lies_across_the_frame_under_the_text_with_equal_margins(an, db, me, storage):
    video = backdrop_video(db, storage, me)
    scene = split_scenes(db, video)[1][0]
    layer = only_layer(upload(an, scene.id), scene.id)
    assert layer["inset_layout"] == "auto"
    inset = layer["inset"]
    left, top, width, height = inset["box"]
    assert (left, width, height, inset["case"]) == (0, 1080, 810, "whole")
    assert inset["gap_px"] == 86 and inset["photo"] == [1600, 1200]
    above, below = top - inset["text_bottom"], 1920 - top - height
    assert abs(above - below) <= 1 and above >= 86 and inset["text_bottom"] > 290
    picture = Image.open(io.BytesIO(an.get(layer["image_url"]).content))
    assert picture.size == (1080, 810)
    assert Image.open(io.BytesIO(an.get(inset["photo_url"]).content)).size == (1600, 1200), "the whole photo"


def test_a_longer_text_moves_it_down_but_not_once_it_was_placed_by_hand(an, db, me, storage):
    video = backdrop_video(db, storage, me)
    scene = split_scenes(db, video)[1][0]
    layer = only_layer(upload(an, scene.id), scene.id)
    top = layer["inset"]["box"][1]
    longer = an.patch(f"/api/scenes/{scene.id}", json={"text": "Hẹ nấu đậu phụ\nmỡ máu cao\ncả nhà cùng ăn"})
    moved = only_layer(longer.json(), scene.id)
    assert moved["inset"]["box"][1] > top and moved["image_url"] != layer["image_url"]

    placed = an.patch(f"/api/layers/{layer['id']}", json={"inset_top_px": 700})
    assert placed.status_code == 200, placed.json()
    by_hand = only_layer(placed.json(), scene.id)
    assert (by_hand["inset_layout"], by_hand["inset"]["box"][1]) == ("manual", 700)
    again = an.patch(f"/api/scenes/{scene.id}", json={"text": "Hẹ"})
    assert only_layer(again.json(), scene.id)["inset"]["box"] == by_hand["inset"]["box"]

    home = an.patch(f"/api/layers/{layer['id']}", json={"inset_layout": "auto"})
    back = only_layer(home.json(), scene.id)
    assert back["inset_top_px"] is None and back["inset"]["box"][1] != 700


def test_its_size_margin_fit_and_cut_are_saved_and_checked(an, db, me, storage):
    video = backdrop_video(db, storage, me)
    scene = split_scenes(db, video)[1][0]
    layer = only_layer(upload(an, scene.id, size=(1080, 1350)), scene.id)

    def patch(body: dict) -> dict:
        response = an.patch(f"/api/layers/{layer['id']}", json=body)
        assert response.status_code == 200, response.json()
        return only_layer(response.json(), scene.id)

    assert patch({"inset_width_pct": 50})["inset"]["box"][2] == 540
    whole = patch({"inset_width_pct": None, "inset_fit": "no_crop", "inset_gap_px": 300})
    assert whole["inset"]["case"] == "shrunk" and whole["inset_gap_px"] == 300
    cut = patch({"inset_fit": None, "inset_gap_px": None, "inset_crop_pct": 0})
    assert cut["inset_crop_pct"] == 0 and cut["inset"]["gap_px"] == 86
    for bad in (
        {"inset_layout": "free"},
        {"inset_width_pct": 20},
        {"inset_gap_px": 301},
        {"inset_fit": "stretch"},
        {"inset_crop_pct": -1},
        {"inset_top_px": 1920},
        {"inset_layout": "manual"},
        {"inset_layout": "auto", "inset_top_px": 700},
    ):
        refused = an.patch(f"/api/layers/{layer['id']}", json=bad)
        assert refused.status_code == 422, bad


def test_a_new_photo_forgets_the_old_ones_cut(an, db, me, storage):
    video = backdrop_video(db, storage, me)
    scene = split_scenes(db, video)[1][0]
    layer = only_layer(upload(an, scene.id), scene.id)
    an.patch(f"/api/layers/{layer['id']}", json={"inset_crop_pct": 10})
    assert only_layer(upload(an, scene.id), scene.id)["inset_crop_pct"] is None


def test_the_videos_margin_and_size_apply_to_insets_that_set_none(an, db, me, storage):
    video = backdrop_video(db, storage, me)
    scene = split_scenes(db, video)[1][0]
    upload(an, scene.id)
    response = an.patch(f"/api/videos/{video.id}", json={"options": {"inset_width_pct": 50, "inset_gap_px": 40}})
    assert response.status_code == 200, response.json()
    inset = only_layer(response.json(), scene.id)["inset"]
    assert (inset["width_pct"], inset["gap_px"], inset["box"][2]) == (50, 40, 540)
    refused = an.patch(f"/api/videos/{video.id}", json={"options": {"inset_gap_px": 301}})
    assert refused.status_code == 422


def test_the_text_never_moves_for_a_laid_out_inset(an, db, me, storage):
    video = backdrop_video(db, storage, me)
    scene = split_scenes(db, video)[1][0]
    layer = only_layer(upload(an, scene.id), scene.id)
    # Placed by hand at the very top: the old square there would send the text to the bottom.
    placed = an.patch(f"/api/layers/{layer['id']}", json={"inset_top_px": 0, "y": 0})
    assert scene_json(placed.json(), scene.id)["placed_at"] is None


def test_the_last_scenes_inset_lies_across_the_frame_too(an, db, me, storage):
    video = backdrop_video(db, storage, me)
    last = split_scenes(db, video)[1][-1]
    inset = only_layer(upload(an, last.id), last.id)["inset"]
    assert inset["box"][2] == 1080 and inset["text_bottom"] > 290


def test_the_last_scenes_goes_under_its_text_though_cumulative_captions_replace_the_others(an, db, me, storage):
    video = backdrop_video(db, storage, me)
    first, _, last = split_scenes(db, video)[1]
    video.options = (video.options or {}) | {"captions": "cumulative"}
    first.voice_text = last.voice_text = "Nấu hẹ với đậu phụ cho cả nhà"
    db.commit()
    assert only_layer(upload(an, first.id), first.id)["inset"]["text_bottom"] == 0, "no text of its own is drawn"
    assert only_layer(upload(an, last.id), last.id)["inset"]["text_bottom"] > 290, "the last scene keeps its text"


def test_an_older_inset_stays_square_until_asked(an, db, me, storage):
    video = backdrop_video(db, storage, me)
    first = split_scenes(db, video)[1][0]

    old = SceneLayer(scene_id=first.id, position=1, kind="photo", style="half", x=540, y=1613, height=32, seconds=60)
    # A wide photo of its own, so that once laid out it reaches both sides.
    storage.save_bytes("videos/old-inset.jpg", photo_bytes(RED, size=(1600, 1200)))
    old.animation, old.image_key = "none", "videos/old-inset.jpg"
    db.add(old)
    db.commit()
    payload = an.get(f"/api/videos/{video.id}").json()
    kept = only_layer(payload, first.id)
    assert kept["inset_layout"] is None and kept["inset"] is None
    assert Image.open(io.BytesIO(an.get(kept["image_url"]).content)).size == (614, 614)
    # The video's margin changes nothing of it, so its MP4 is not marked outdated.
    db.expire_all()
    video = db.get(Video, video.id)
    before = render_signature(video, *split_scenes(db, video))
    video.options = (video.options or {}) | {"inset_gap_px": 200}
    db.commit()
    assert render_signature(video, *split_scenes(db, video)) == before

    switched = an.patch(f"/api/layers/{kept['id']}", json={"inset_layout": "auto"})
    assert only_layer(switched.json(), first.id)["inset"]["box"][2] == 1080
    undone = an.patch(f"/api/layers/{kept['id']}", json={"inset_layout": None})
    assert only_layer(undone.json(), first.id)["inset"] is None


def test_a_photo_with_no_room_or_too_small_is_warned_about(an, db, me, storage):
    video = backdrop_video(db, storage, me)
    scene = split_scenes(db, video)[1][0]
    upload(an, scene.id, size=(400, 300))
    warnings = scene_json(an.get(f"/api/videos/{video.id}").json(), scene.id)["warnings"]
    assert any("phóng to hơn 2 lần" in message for message in warnings)
    low = an.patch(f"/api/scenes/{scene.id}", json={"text_position": [540, 1500]})
    warnings = scene_json(low.json(), scene.id)["warnings"]
    assert any("không đủ chỗ dưới chữ" in message for message in warnings)


def test_the_preview_shows_it_over_the_title_picture(an, db, me, storage):
    video = backdrop_video(db, storage, me)
    title, scenes = split_scenes(db, video)
    storage.save_bytes(title.image_key, photo_bytes(BLUE))
    layer = only_layer(upload(an, scenes[0].id), scenes[0].id)
    url = scene_json(an.get(f"/api/videos/{video.id}").json(), scenes[0].id)["preview_url"]
    frame = Image.open(io.BytesIO(an.get(url).content)).convert("RGB")
    left, top, width, height = layer["inset"]["box"]
    inside = frame.getpixel((left + 8, top + height // 2))
    under = frame.getpixel((540, top + height + 40))
    assert inside[0] > 180 and inside[2] < 100, "the inset, edge to edge"
    assert under[2] > 150 and under[0] < 100, "the title scene's picture"


def test_the_render_job_hands_the_layout_and_its_switch(committed, tmp_path, monkeypatch):  # noqa: F811
    from reels_render import RenderError

    user = add_user(committed)
    storage = DirectoryStorage(tmp_path / "storage")
    with committed() as db:
        video = make_video(db, storage, user, scene_count=2, seconds=2)
        video.voice_enabled = False
        video.mode = "single"
        for position, scene in enumerate(split_scenes(db, video)[1], start=1):
            db.add(
                SceneLayer(
                    scene_id=scene.id,
                    position=position,
                    kind="photo",
                    style="half",
                    x=540,
                    y=1613,
                    height=32,
                    seconds=60,
                    animation="none",
                    inset_layout="auto",
                )
            )
        db.commit()
        video_id = video.id
    handed = {}

    def fake_render(script, output, options, **_):
        handed["layers"] = [[(layer.inset_layout, layer.inset_gap_px) for layer in s.layers] for s in script.scenes]
        handed["switch"] = options.inset_layout
        raise RenderError("dừng trước FFmpeg")

    monkeypatch.setattr(jobs, "render_video", fake_render)
    render(committed, storage, video_id, user.id)
    assert handed == {"layers": [[("auto", 86)], [("auto", 86)]], "switch": True}


def test_the_assistant_lays_one_out_and_places_it(mcp_client, db, storage):  # noqa: F811
    user, _, tokens, _ = grant(mcp_client, db)
    token = tokens["access_token"]
    video = backdrop_video(db, storage, user)
    scene = split_scenes(db, video)[1][0]
    added = call(mcp_client, token, "add_layer", scene_id=scene.id, kind="photo")
    assert not added.get("isError"), added
    layer_id = db.scalar(select(SceneLayer.id).where(SceneLayer.scene_id == scene.id))
    sized = call(mcp_client, token, "update_layer", layer_id=layer_id, inset_width_pct=60, inset_top_px=800)
    assert not sized.get("isError"), sized
    row = db.get(SceneLayer, layer_id)
    db.refresh(row)
    assert (row.inset_layout, row.inset_width_pct, row.inset_top_px) == ("manual", 60, 800)
    reset = call(mcp_client, token, "update_layer", layer_id=layer_id, inset_layout="auto", reset_inset_defaults=True)
    assert not reset.get("isError"), reset
    db.refresh(row)
    assert (row.inset_layout, row.inset_width_pct, row.inset_top_px) == ("auto", None, None)
    settings = call(mcp_client, token, "set_video_options", video_id=video.id, inset_gap_px=50)
    assert not settings.get("isError"), settings
