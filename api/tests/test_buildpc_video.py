"""Making a "Săn Sale Build PC" video (docs/decisions/2026-12-03-buildpc-video.md): the scenes come from the episode's
data with no AI call and no job, and the mode is never switched to or from."""

import io

import pytest
from conftest import first_topic, login, make_user
from PIL import Image
from sqlalchemy import func, select
from test_affiliate_accounts import product
from test_buildpc import EPISODE, SERIES

from reels_api import product_images
from reels_api.buildpc_scenes import NEEDS_PHOTO
from reels_api.models import Job, Scene, Video, VideoAffiliateProduct
from reels_api.videos import GROUP_VIDEO_MODES, MODES


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


def make(an, db, **extra):
    body = {"topic": "", "knowledge_topic_id": first_topic(db).id, "video_mode": "buildpc", "episode": EPISODE, **extra}
    return an.post("/api/videos", json=body)


def test_an_episode_makes_a_video_with_its_scenes_and_no_job(an, db):
    response = make(an, db)
    assert response.status_code == 201, response.text
    video = db.get(Video, response.json()["id"])
    assert video.mode == "buildpc" and video.has_script and video.hand_written
    assert video.buildpc["part"] == "MAINBOARD" and video.topic == "Săn Sale Build PC tập 01: Mainboard"
    scenes = db.scalars(select(Scene).where(Scene.video_id == video.id).order_by(Scene.position)).all()
    assert [s.is_title for s in scenes] == [True] + [False] * 7  # a standalone episode: eight scenes
    assert scenes[0].text == "BUILD PC THEO KIỂU SĂN SALE" and scenes[-1].text == "BUILD PC MỚI · NÂNG CẤP MAIN"
    assert all(s.voice_text for s in scenes)
    assert db.scalar(select(func.count()).select_from(Job)) == 0  # no script job, no photo search


def test_a_series_episode_has_the_series_scenes_too(an, db):
    video = db.get(Video, make(an, db, episode={**EPISODE, "series": SERIES}).json()["id"])
    assert db.scalar(select(func.count()).where(Scene.video_id == video.id)) == 10


def test_a_bad_episode_is_refused_and_nothing_is_made(an, db):
    response = make(an, db, episode={**EPISODE, "part": ""})
    assert response.status_code == 422 and "tên linh kiện" in response.json()["message"]
    assert make(an, db, episode=None).status_code == 422
    assert db.scalar(select(func.count()).select_from(Video)) == 0


def test_an_episode_cannot_be_written_by_hand(an, db):
    assert make(an, db, mode="manual").status_code == 422


def test_the_mode_is_not_switched_to_or_from_buildpc(an, db):
    episode = db.get(Video, make(an, db).json()["id"])
    assert an.patch(f"/api/videos/{episode.id}", json={"mode": "slides"}).status_code == 409
    plain = an.post(
        "/api/videos", json={"topic": "rau mầm", "knowledge_topic_id": first_topic(db).id, "mode": "manual"}
    ).json()
    assert an.patch(f"/api/videos/{plain['id']}", json={"mode": "buildpc"}).status_code == 409
    assert an.patch(f"/api/videos/{episode.id}", json={"mode": "buildpc"}).status_code == 200  # no change is fine


def test_a_group_cannot_default_to_the_episode_mode():
    assert "buildpc" in MODES and "buildpc" not in GROUP_VIDEO_MODES


def _picture() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (300, 200), "red").save(out, "PNG")
    return out.getvalue()


def test_an_episode_from_a_product_attaches_it_and_gives_its_picture_to_the_photo_scenes(an, db, storage):
    row = product(db, _first_user(db), name="Card đồ hoạ")
    product_images.save(storage, row, _picture())
    db.commit()
    response = make(an, db, product_id=row.id)
    assert response.status_code == 201, response.text
    video = db.get(Video, response.json()["id"])
    assert (
        db.scalar(select(VideoAffiliateProduct.product_id).where(VideoAffiliateProduct.video_id == video.id)) == row.id
    )
    by_template = {r["id"]: db.get(Scene, r["scene_id"]) for r in video.buildpc["scenes"]}
    for template_id, scene in by_template.items():
        assert bool(scene.image_key) == (template_id in NEEDS_PHOTO), template_id
        if scene.image_key:
            assert storage.exists(scene.image_key)
    assert make(an, db, product_id=row.id + 999).status_code == 404


def test_a_product_that_is_not_approved_is_refused_and_no_video_is_made(an, db):
    row = product(db, _first_user(db), status="draft")
    response = make(an, db, product_id=row.id)
    assert response.status_code == 409 and response.json()["code"] == "product_not_approved"
    assert db.scalar(select(func.count()).select_from(Video)) == 0


def _first_user(db):
    from reels_api.models import User

    return db.scalars(select(User)).first()
