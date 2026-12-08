"""Pictures per scene of a Săn Sale episode, and features that keep their voice and picture when moved
(docs/decisions/2026-12-07-sansale-scene-photos.md)."""

import importlib.util
import io
from pathlib import Path

import pytest
from conftest import first_topic, login, make_user, needs_ffmpeg
from PIL import Image
from test_sansale import BUILD
from test_sansale_clips import sample  # noqa: F401  (a fixture)

from reels_api import sansale, sansale_render, sansale_voice
from reels_api.models import Video

WIFI = {"label": "Wi-Fi 6", "sub": "", "caption": "Có sẵn wifi"}
RAM = {"label": "4 khe RAM", "sub": "", "caption": "Bốn khe RAM"}


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


def made(an, db, **extra) -> int:
    body = {"topic": "", "knowledge_topic_id": first_topic(db).id, "kind": "sansale-buildpc"}
    response = an.post("/api/videos", json={**body, "episode": {**BUILD, **extra}})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def patch(an, video_id, **episode) -> dict:
    response = an.patch(f"/api/sansale/{video_id}", json={"episode": episode})
    assert response.status_code == 200, response.text
    return response.json()["sansale"]


def picture(width=1000, height=900, mode="RGB", colour=(20, 30, 40)) -> bytes:
    out = io.BytesIO()
    Image.new(mode, (width, height), colour).save(out, "PNG")
    return out.getvalue()


def upload(an, video_id, data):
    return an.post(f"/api/sansale/{video_id}/photos", files={"file": ("a.png", data, "image/png")})


def test_a_picture_is_checked_and_kept(an, db):
    video_id = made(an, db)
    added = upload(an, video_id, picture())
    assert added.status_code == 201, added.text
    assert added.json()["warnings"] == [] and added.json()["transparent"] is False
    assert an.get(added.json()["url"]).status_code == 200
    assert upload(an, video_id, picture()).json()["media_id"] == added.json()["media_id"]  # the same bytes once
    small = upload(an, video_id, picture(600, 600)).json()
    assert small["warnings"] == ["Ảnh nhỏ, có thể mờ khi zoom"]
    clear = upload(an, video_id, picture(mode="RGBA", colour=(0, 0, 0, 0))).json()
    assert clear["transparent"] is True
    tiny = upload(an, video_id, picture(300, 900))
    assert tiny.status_code == 422 and "400 px" in tiny.json()["message"]
    assert upload(an, video_id, b"<html></html>").status_code == 422


def test_moving_a_feature_takes_its_voice_and_picture_along(an, db):
    video_id = made(an, db)
    media = upload(an, video_id, picture()).json()["media_id"]
    state = patch(an, video_id, features=[WIFI, RAM], voice={"on": True, "lines": {"f1": "Có sẵn wai phai"}})
    first, second = state["episode"]["features"]
    assert state["episode"]["feature_mode"] == "own_photo"
    assert state["episode"]["voice"]["lines"] == {f"f:{first['id']}": "Có sẵn wai phai"}

    video = db.get(Video, video_id)
    line = sansale_voice.lines_of(video.sansale["episode"])
    spoken = next(item for item in line if item["key"] == f"f:{first['id']}")
    made_line = {
        "sig": sansale_voice.signature_of(video, spoken["text"]),
        "seconds": 2.0,
        "file": "x",
        "words": [],
        "voice": "v",
        "fallback": False,
    }
    video.sansale = {**video.sansale, "voice_made": {spoken["key"]: made_line}}
    db.commit()

    moved = patch(an, video_id, features=[second, {**first, "photo_media": media, "photo_query": "wifi b760m"}])
    assert [item["id"] for item in moved["episode"]["features"]] == [second["id"], first["id"]]
    assert moved["episode"]["features"][1]["photo_media"] == media
    kept = next(item for item in moved["voice"]["lines"] if item["key"] == f"f:{first['id']}")
    assert kept["label"] == "Tính năng 2" and kept["made"]["seconds"] == 2.0
    # A removed feature's line goes with it.
    assert patch(an, video_id, features=[second])["episode"]["voice"]["lines"] == {}


def test_a_picture_of_another_video_is_refused(an, db):
    video_id = made(an, db)
    refused = an.patch(f"/api/sansale/{video_id}", json={"episode": {"photo_media": 7}})
    assert refused.status_code == 422 and refused.json()["code"] == "invalid_photo"


def legacy_episode() -> dict:
    """An episode as stored before ids: features without them, voice lines by number."""
    voice = {"on": True, "lines": {"f1": "Một", "f2": "Hai"}}
    return sansale.check_episode({**BUILD, "features": [WIFI, RAM], "voice": voice}, "sansale-buildpc")


def migration():
    path = Path(__file__).resolve().parents[1] / "migrations" / "versions" / "0164_sansale_feature_ids.py"
    spec = importlib.util.spec_from_file_location("m0164", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_migration_keeps_the_last_renders_fingerprint():
    before = legacy_episode()
    stored = {"episode": before, "voice_made": {"f2": {"sig": "s"}}}
    after = migration().keyed(stored)
    episode = after["episode"]
    ids = [item["id"] for item in episode["features"]]
    assert episode["feature_mode"] == "legacy"
    assert episode["voice"]["lines"] == {f"f:{ids[0]}": "Một", f"f:{ids[1]}": "Hai"}
    assert list(after["voice_made"]) == [f"f:{ids[1]}"]
    assert sansale.signature(episode, "sansale-buildpc") == sansale.signature(before, "sansale-buildpc")
    # Saving it again, unchanged, keeps it legacy and its fingerprint.
    saved = sansale.settle(sansale.check_episode(episode, "sansale-buildpc"), episode)
    assert saved["feature_mode"] == "legacy"
    assert sansale.signature(saved, "sansale-buildpc") == sansale.signature(before, "sansale-buildpc")


def test_a_picture_on_one_feature_leaves_legacy():
    old = migration().keyed({"episode": legacy_episode()})["episode"]
    features = [{**old["features"][0], "photo_media": 1}, old["features"][1]]
    saved = sansale.settle(sansale.check_episode({**old, "features": features}, "sansale-buildpc"), old)
    assert saved["feature_mode"] == "own_photo"


def test_what_the_template_gets():
    episode = sansale.settle(
        sansale.check_episode(
            {**BUILD, "photo_media": 1, "features": [{**WIFI, "photo_media": 2}, RAM]}, "sansale-buildpc"
        )
    )
    own = {
        "1": {"file": "a.png", "transparent": True, "aspect": 1.0},
        "2": {"file": "b.jpg", "transparent": False, "aspect": 1.5},
    }
    ep = sansale_render.props_of(Video(id=5, sansale={"episode": episode}), None, None, own)["ep"]
    assert (ep["photo"], ep["photoTransparent"], ep["boardPhoto"]) == ("a.png", True, True)
    assert ep["features"][0]["photo"] == "b.jpg" and "photo" not in ep["features"][1]
    assert "id" not in ep["features"][0] and "photo_media" not in ep
    old = sansale_render.props_of(Video(id=5, sansale={"episode": legacy_episode()}), "stock.webp")["ep"]
    assert "boardPhoto" not in old and "feature_mode" not in old


def test_a_point_stays_with_its_picture(an, db):
    video_id = made(an, db)
    first, second = (upload(an, video_id, picture(colour=(n, n, n))).json()["media_id"] for n in (1, 2))
    spot = {"x": 0.8, "y": 0.33}
    state = patch(an, video_id, photo_media=first, point=spot, features=[{**WIFI, "photo_media": first}, RAM])
    assert state["episode"]["point"] == spot
    feature, bare = state["episode"]["features"]

    kept = patch(an, video_id, features=[{**feature, "point": spot}, {**bare, "point": spot}])["episode"]
    assert kept["features"][0]["point"] == spot
    assert "point" not in kept["features"][1]  # no picture, nothing to point at

    # A new picture drops the old point; a point sent with the picture is that picture's.
    changed = patch(an, video_id, photo_media=second, features=[{**kept["features"][0], "photo_media": second}, bare])
    assert "point" not in changed["episode"] and "point" not in changed["episode"]["features"][0]
    again = patch(an, video_id, point={"x": 2, "y": 0.5})["episode"]
    assert again["point"] == {"x": 1.0, "y": 0.5}
    assert "point" not in patch(an, video_id, point=None)["episode"]


def test_the_template_gets_a_point_with_its_pictures_shape():
    spot = {"x": 0.2, "y": 0.4}
    episode = sansale.settle(
        sansale.check_episode(
            {**BUILD, "photo": 9, "point": spot, "features": [{**WIFI, "photo_media": 2, "point": spot}, RAM]},
            "sansale-buildpc",
        )
    )
    own = {"2": {"file": "b.jpg", "transparent": False, "aspect": 1.5}}
    video = Video(id=5, sansale={"episode": episode})
    ep = sansale_render.props_of(video, "stock.webp", None, own, 0.75)["ep"]
    assert (ep["point"], ep["photoAspect"]) == (spot, 0.75)
    assert (ep["features"][0]["point"], ep["features"][0]["aspect"]) == (spot, 1.5)
    assert "point" not in ep["features"][1]
    # An episode without a point renders and fingerprints as it did.
    plain = sansale.check_episode(BUILD, "sansale-buildpc")
    assert "point" not in plain and "point" in sansale.RENDER_FIELDS


@needs_ffmpeg
def test_a_clip_is_uploaded_for_a_feature_but_not_accepted_as_the_product_picture(an, db, sample):  # noqa: F811
    video_id = made(an, db)
    added = an.post(
        f"/api/sansale/{video_id}/clips",
        files={"file": ("c.mp4", sample, "video/mp4")},
        data={"start": "1", "seconds": "3"},
    )
    assert added.status_code == 201, added.text
    media = added.json()["media_id"]
    assert added.json()["kind"] == "video" and added.json()["seconds"] == 3.0
    saved = patch(an, video_id, features=[{**WIFI, "photo_media": media}])
    assert saved["episode"]["features"][0]["photo_media"] == media
    assert an.get(added.json()["url"]).headers["content-type"] == "video/mp4"
    refused = an.patch(f"/api/sansale/{video_id}", json={"episode": {"photo_media": media}})
    assert refused.status_code == 422
