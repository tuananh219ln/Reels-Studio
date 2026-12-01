"""Delete many videos at once (docs/decisions/2026-11-28-bulk-delete-videos.md; posted videos may go since
2026-12-01-delete-posted-videos.md)."""

from datetime import UTC, datetime

import pytest
from conftest import client_for, login, make_user, make_video

from reels_api.models import Job, PostMetrics, Publication, Video


@pytest.fixture
def an_user(db):
    return make_user(db)


@pytest.fixture
def an(client, an_user):
    login(client)
    return client


@pytest.fixture
def binh_user(db):
    return make_user(db, email="binh@doi.vn", name="Trần Bình")


def reasons(answer) -> dict[int, str]:
    return {item["id"]: item["reason"] for item in answer["skipped"]}


def test_many_videos_are_deleted_at_once(an, db, an_user, storage):
    videos = [make_video(db, storage, an_user, scene_count=1) for _ in range(3)]
    ids = [video.id for video in videos]

    answer = an.post("/api/video-bulk/delete", json={"ids": ids})

    assert answer.status_code == 200
    assert answer.json()["deleted"] == 3 and answer.json()["skipped"] == []
    db.expire_all()
    assert db.query(Video).filter(Video.id.in_(ids)).count() == 0


def test_a_running_and_a_teammates_video_are_skipped_not_deleted(an, db, an_user, binh_user, storage):
    plain = make_video(db, storage, an_user, scene_count=1)
    running = make_video(db, storage, an_user, scene_count=1)
    theirs = make_video(db, storage, binh_user, scene_count=1)
    held = make_video(db, storage, an_user, scene_count=1)
    db.add(Job(video_id=running.id, kind="render", status="running", created_by_id=an_user.id))
    db.add(Publication(video_id=held.id, platform="youtube", status="scheduled", created_by_id=binh_user.id))
    db.commit()
    ids = [plain.id, running.id, theirs.id, held.id]

    answer = an.post("/api/video-bulk/delete", json={"ids": ids}).json()

    assert answer["deleted"] == 1
    assert reasons(answer) == {
        running.id: "rendering",
        theirs.id: "forbidden",
        held.id: "forbidden",
    }
    db.expire_all()
    assert {video.id for video in db.query(Video).filter(Video.id.in_(ids))} == {
        running.id,
        theirs.id,
        held.id,
    }


def test_the_preview_counts_what_would_go_and_what_would_not(an, db, an_user, storage):
    plain = make_video(db, storage, an_user, scene_count=1)
    scheduled = make_video(db, storage, an_user, scene_count=1)
    posted = make_video(db, storage, an_user, scene_count=1)
    db.add(Publication(video_id=scheduled.id, platform="facebook", status="scheduled", created_by_id=an_user.id))
    db.add(Publication(video_id=posted.id, platform="facebook", status="published", created_by_id=an_user.id))
    db.commit()

    answer = an.post("/api/video-bulk/delete/preview", json={"ids": [plain.id, scheduled.id, posted.id]}).json()

    # "published" is part of "count": those go too, and the dialog warns about them.
    assert answer == {"count": 3, "scheduled": 1, "published": 1, "rendering": 0, "forbidden": 0}
    db.expire_all()
    assert db.query(Video).count() == 3


def test_a_posted_video_is_deleted_with_its_post_and_its_numbers(an, db, an_user, storage):
    posted = make_video(db, storage, an_user, scene_count=1)
    post = Publication(video_id=posted.id, platform="facebook", status="published", created_by_id=an_user.id)
    db.add(post)
    db.flush()
    db.add(PostMetrics(publication_id=post.id, window="latest", views=1200, measured_at=datetime.now(UTC)))
    db.commit()
    video_id, post_id = posted.id, post.id

    answer = an.post("/api/video-bulk/delete", json={"ids": [video_id]}).json()

    assert answer["deleted"] == 1 and answer["skipped"] == []
    db.expire_all()
    assert db.get(Video, video_id) is None
    assert db.get(Publication, post_id) is None
    assert db.query(PostMetrics).filter_by(publication_id=post_id).count() == 0


def test_a_posted_video_with_a_teammates_post_is_still_kept(an, db, an_user, binh_user, storage):
    video = make_video(db, storage, an_user, scene_count=1)
    db.add(Publication(video_id=video.id, platform="facebook", status="published", created_by_id=binh_user.id))
    db.commit()

    answer = an.post("/api/video-bulk/delete", json={"ids": [video.id]}).json()

    assert answer["deleted"] == 0 and reasons(answer) == {video.id: "forbidden"}


def test_ids_are_required_and_at_most_500(an):
    assert an.post("/api/video-bulk/delete", json={"ids": []}).status_code == 422
    assert an.post("/api/video-bulk/delete", json={"ids": list(range(1, 502))}).status_code == 422


def test_signing_in_is_required(app):
    assert client_for(app).post("/api/video-bulk/delete", json={"ids": [1]}).status_code == 401
