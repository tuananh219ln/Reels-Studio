"""A "Săn Sale" video (docs/decisions/2026-12-05-sansale-video-kind.md): made from an episode alone, with no scenes, no
script and no job; edited a part at a time; and told when its data changed after the last render."""

import pytest
from conftest import first_topic, login, make_user
from sqlalchemy import func, select
from test_sansale import BUILD, REVIEW

from reels_api import sansale
from reels_api.models import Job, Scene, Video


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


def make(an, db, kind="sansale-buildpc", episode=BUILD, **extra):
    body = {"topic": "", "knowledge_topic_id": first_topic(db).id, "kind": kind, "episode": episode, **extra}
    return an.post("/api/videos", json=body)


def problems(response) -> dict:
    return {item["id"]: item for item in response.json()["sansale"]["problems"]}


def test_an_episode_makes_a_video_with_no_scenes_no_script_and_no_job(an, db):
    response = make(an, db)
    assert response.status_code == 201, response.text
    body = response.json()
    video = db.get(Video, body["id"])
    assert video.kind == "sansale-buildpc" and not video.has_script and video.topic == "INTEL CORE I5-12400F"
    assert db.scalar(select(func.count()).where(Scene.video_id == video.id)) == 0
    assert db.scalar(select(func.count()).select_from(Job)) == 0
    assert body["kind"] == "sansale-buildpc" and body["can_render"] is False and body["scenes"] == []
    assert body["sansale"]["episode"]["hook"] == BUILD["hook"] and body["sansale"]["rendered"] is False
    # Nothing is wrong with the data; the post still has no title and no affiliate link.
    assert set(problems(response)) == {"no_title", "no_affiliate"}


def test_a_review_is_made_the_same_way_with_its_review_block(an, db):
    response = make(an, db, kind="sansale-review", episode=REVIEW)
    assert response.status_code == 201, response.text
    assert response.json()["sansale"]["episode"]["review"]["score"] == 8.5


def test_a_bad_episode_is_refused_and_nothing_is_made(an, db):
    response = make(an, db, episode={**BUILD, "theme": "nope"})
    assert response.status_code == 422 and response.json()["code"] == "invalid_sansale"
    assert make(an, db, episode=None).status_code == 422
    assert make(an, db, mode="manual").status_code == 422
    assert db.scalar(select(func.count()).select_from(Video)) == 0


def test_a_video_of_scenes_is_still_chia_canh(an, db):
    response = an.post("/api/videos", json={"topic": "x", "knowledge_topic_id": first_topic(db).id, "mode": "manual"})
    assert response.status_code == 201
    body = response.json()
    assert body["kind"] == "chia-canh" and body["sansale"] is None


def test_a_build_pc_episode_queues_the_sansale_render_job_and_a_review_cannot_yet(an, db):
    video_id = make(an, db).json()["id"]
    response = an.post(f"/api/videos/{video_id}/render")
    assert response.status_code == 200, response.text
    job = db.scalar(select(Job).where(Job.video_id == video_id))
    assert (job.kind, job.status) == ("sansale_render", "queued")
    assert response.json()["status"]["code"] == "queued"
    review = make(an, db, kind="sansale-review", episode=REVIEW).json()["id"]
    refused = an.post(f"/api/videos/{review}/render")
    assert refused.status_code == 409 and refused.json()["code"] == "sansale_render_soon"


def test_an_episode_that_is_not_filled_in_is_not_rendered(an, db):
    video_id = make(an, db).json()["id"]
    an.patch(f"/api/sansale/{video_id}", json={"episode": {"brand": ""}})
    response = an.post(f"/api/videos/{video_id}/render")
    assert response.status_code == 409 and response.json()["code"] == "sansale_blocked"
    assert db.scalar(select(func.count()).select_from(Job)) == 0


def patch(an, video_id, **body):
    return an.patch(f"/api/sansale/{video_id}", json=body)


def rendered(db, video_id):
    """As if a render had finished on the data now stored."""
    video = db.get(Video, video_id)
    video.sansale = {**video.sansale, "rendered": sansale.signature(video.sansale["episode"], video.kind)}
    db.commit()


def test_a_partial_change_keeps_the_rest_and_returns_the_fresh_problems(an, db):
    video_id = make(an, db).json()["id"]
    response = patch(an, video_id, episode={"variants": {"hook": "slam"}, "stamp": "HOT"})
    assert response.status_code == 200, response.text
    episode = response.json()["sansale"]["episode"]
    assert episode["variants"] == {**BUILD["variants"], "hook": "slam"} and episode["stamp"] == "HOT"
    assert episode["hook"] == BUILD["hook"]
    response = patch(an, video_id, post_title="CPU 6 nhân giảm 550K")
    assert "no_title" not in problems(response) and response.json()["title"] == "CPU 6 nhân giảm 550K"


def test_a_change_after_a_render_says_so_until_it_is_rendered_again(an, db):
    video_id = make(an, db).json()["id"]
    rendered(db, video_id)
    assert "outdated" not in problems(patch(an, video_id, post_title="Tiêu đề"))  # the title is not in the MP4
    response = patch(an, video_id, episode={"hook": ["A", "B", "C"]})
    assert problems(response)["outdated"]["message"] == "Dữ liệu đã đổi, chưa render lại."
    assert response.json()["sansale"]["outdated"] is True
    rendered(db, video_id)
    assert "outdated" not in problems(patch(an, video_id, post_title="Khác"))
    # A new template (colours, font) needs a new render too.
    assert "outdated" in problems(patch(an, video_id, episode={"theme": "aurora"}))
    rendered(db, video_id)
    assert "outdated" in problems(patch(an, video_id, episode={"variants": {"price": "tag"}}))


def test_a_price_change_restarts_its_age_and_other_changes_do_not(an, db):
    video_id = make(an, db).json()["id"]
    video = db.get(Video, video_id)
    old = "2026-12-01T00:00:00+00:00"
    video.sansale = {**video.sansale, "episode": {**video.sansale["episode"], "priced_at": old}}
    db.commit()
    first = patch(an, video_id, episode={"stamp": "HOT"})
    assert first.json()["sansale"]["episode"]["priced_at"] == old and "price_old" in problems(first)
    second = patch(an, video_id, episode={"dealPrice": 2_300_000})
    assert second.json()["sansale"]["episode"]["priced_at"] != old and "price_old" not in problems(second)


def test_what_is_half_typed_is_kept_and_named(an, db):
    video_id = make(an, db).json()["id"]
    response = patch(an, video_id, episode={"hook": ["", "GIẢM", "550K?!"], "dealPrice": 3_000_000})
    assert response.status_code == 200, response.text
    got = problems(response)
    assert response.json()["sansale"]["episode"]["hook"][0] == "" and {"empty", "price_order"} <= set(got)
    assert got["price_order"]["field"] == "sansale-price"
    assert patch(an, video_id, episode={"theme": "nope"}).status_code == 422


def test_only_a_sansale_video_has_an_episode_to_edit(an, db):
    scenes = an.post("/api/videos", json={"topic": "x", "knowledge_topic_id": first_topic(db).id, "mode": "manual"})
    response = patch(an, scenes.json()["id"], post_title="x")
    assert response.status_code == 409 and response.json()["code"] == "not_sansale"
    assert patch(an, 999_999, post_title="x").status_code == 404
