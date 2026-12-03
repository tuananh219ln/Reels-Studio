"""The scene chain of a "Săn Sale Build PC" video (buildpc_jobs.py): "Dựng cảnh" queues the narration when some is
missing, then one motion job per scene, each queued when the one before it has finished. The jobs are not run here
(no HyperFrames): a finished job is marked done and `after_job`, which the worker calls, queues the next."""

import pytest
from conftest import first_topic, login, make_user
from sqlalchemy import select
from test_buildpc import EPISODE, SERIES

from reels_api import buildpc_jobs
from reels_api.models import Job, Scene, Video


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


def make(an, db, voice=True, **extra) -> Video:
    body = {
        "topic": "",
        "knowledge_topic_id": first_topic(db).id,
        "video_mode": "buildpc",
        "episode": {**EPISODE, "series": SERIES},
        **extra,
    }
    video = db.get(Video, an.post("/api/videos", json=body).json()["id"])
    video.voice_enabled = voice
    db.commit()
    return video


def active(db, video) -> Job | None:
    return db.scalar(select(Job).where(Job.video_id == video.id, Job.status.in_(("queued", "running"))))


def finish(db, job, storage):
    job.status = "done"
    db.commit()
    buildpc_jobs.after_job(db, job, storage)


def test_the_scenes_are_remembered_with_their_template_ids(an, db):
    video = make(an, db)
    ids = [template for _, template in buildpc_jobs.scene_ids(video)]
    assert ids[0] == "intro" and ids[-1] == "progress" and len(ids) == 10
    scene_ids = [scene_id for scene_id, _ in buildpc_jobs.scene_ids(video)]
    assert scene_ids == [
        s.id for s in db.scalars(select(Scene).where(Scene.video_id == video.id).order_by(Scene.position))
    ]


def test_building_queues_the_narration_first_when_some_is_missing(an, db):
    video = make(an, db)
    assert an.post(f"/api/buildpc/{video.id}/build").status_code == 200
    job = active(db, video)
    assert job.kind == "voice"
    db.refresh(video)
    assert len(video.buildpc["build"]["todo"]) == 10 and "error" not in video.buildpc["build"]


def test_the_chain_makes_every_scene_in_order_then_ends(an, db, storage):
    video = make(an, db, voice=False)  # no narration to make: the first scene's motion is queued at once
    assert an.post(f"/api/buildpc/{video.id}/build").status_code == 200
    made = []
    for _ in range(12):
        job = active(db, video)
        if job is None:
            break
        assert job.kind == "motion"
        made.append(job.scene_id)
        finish(db, job, storage)
    assert made == [scene_id for scene_id, _ in buildpc_jobs.scene_ids(video)]
    db.refresh(video)
    assert "build" not in video.buildpc and active(db, video) is None


def test_a_scene_motion_holds_the_episode_data_and_the_narration_seconds(an, db):
    video = make(an, db, voice=False)
    scenes = db.scalars(select(Scene).where(Scene.video_id == video.id).order_by(Scene.position)).all()
    scenes[0].seconds = 6.5
    db.commit()
    an.post(f"/api/buildpc/{video.id}/build")
    db.refresh(scenes[0])
    assert scenes[0].motion["seconds"] == 6.5 and 'id="bpintro"' in scenes[0].motion["html"]
    assert scenes[0].motion["pending"] is True


def test_a_finished_scene_gets_the_template_sounds_and_keeps_the_members_own(an, db, storage):
    video = make(an, db, voice=False)
    first = db.scalars(select(Scene).where(Scene.video_id == video.id).order_by(Scene.position)).first()
    from reels_api.models import SceneSound

    first.sounds.append(SceneSound(sound="click", start=1.0, origin="manual"))
    db.commit()
    an.post(f"/api/buildpc/{video.id}/build")
    finish(db, active(db, video), storage)
    db.refresh(first)
    assert {s.origin for s in first.sounds} == {"manual", buildpc_jobs.SFX_ORIGIN}
    assert [s.sound for s in first.sounds if s.origin == buildpc_jobs.SFX_ORIGIN] == ["whoosh"]


def test_a_scene_that_cannot_be_made_stops_the_chain_with_its_reason(an, db, storage):
    video = make(an, db, voice=False)
    features = next(i for i, t in buildpc_jobs.scene_ids(video) if t == "features")
    db.get(Scene, features).seconds = 1.0  # too short for two features
    db.commit()
    an.post(f"/api/buildpc/{video.id}/build")
    for _ in range(12):
        job = active(db, video)
        if job is None:
            break
        finish(db, job, storage)
    db.refresh(video)
    assert "features:" in video.buildpc["build"]["error"] and "quá ngắn" in video.buildpc["build"]["error"]
    assert active(db, video) is None


def test_a_voice_job_of_a_plain_video_starts_nothing(an, db, storage):
    video = make(an, db)
    video.buildpc = {k: v for k, v in video.buildpc.items() if k != "build"}  # never asked to build
    db.commit()
    from reels_api import routes_videos

    routes_videos._enqueue(db, video, "voice", type("Me", (), {"user_id": video.created_by_id})())
    db.commit()
    finish(db, active(db, video), storage)
    assert active(db, video) is None


def test_only_an_episode_video_can_be_built(an, db):
    plain = an.post(
        "/api/videos", json={"topic": "rau mầm", "knowledge_topic_id": first_topic(db).id, "mode": "manual"}
    )
    assert an.post(f"/api/buildpc/{plain.json()['id']}/build").status_code == 409
