"""A Săn Sale video's cover image (docs/decisions/2026-12-10-sansale-cover-still.md): the render makes it and keeps it as
the thumbnail, Facebook and YouTube are sent it, and "Đổi ảnh khác" replaces it. Remotion is replaced as in
test_sansale_render.py (the real one needs Node and Chrome; CI renders a sample in the worker image)."""

import io

import pytest
from conftest import login, make_user, needs_ffmpeg
from PIL import Image
from sqlalchemy import select
from test_sansale import BUILD
from test_sansale_render import queue, remotion  # noqa: F401  (remotion is a fixture)
from worker_helpers import committed, job_row  # noqa: F401  (committed is a fixture)

from reels_api import jobs, sansale_render
from reels_api.models import User, Video


def picture(color, size=(1080, 1920), kind="JPEG") -> bytes:
    data = io.BytesIO()
    Image.new("RGB", size, color).save(data, kind)
    return data.getvalue()


def fake_cover(monkeypatch, color="red"):
    def make(props, out):
        out.write_bytes(picture(color))
        return out

    monkeypatch.setattr(sansale_render, "render_cover", make)


@needs_ffmpeg
def test_the_render_keeps_the_designed_cover_as_the_thumbnail(committed, storage, remotion, monkeypatch):  # noqa: F811
    fake_cover(monkeypatch)
    video_id, job_id = queue(committed, storage)
    jobs.run_job(job_id, committed, storage)
    with committed() as db:
        video = db.get(Video, video_id)
        assert storage.path(video.thumbnail_key).read_bytes() == picture("red")
        assert sansale_render.cover_bytes(storage, video) == picture("red")


@needs_ffmpeg
def test_a_cover_that_cannot_be_made_leaves_a_frame_of_the_hook_as_the_thumbnail(  # noqa: F811
    committed, storage, remotion, monkeypatch
):
    def broken(props, out):
        raise sansale_render.SansaleRenderError("Ảnh bìa lỗi", "boom")

    monkeypatch.setattr(sansale_render, "render_cover", broken)
    video_id, job_id = queue(committed, storage)
    jobs.run_job(job_id, committed, storage)
    assert job_row(committed, job_id).status == "done"
    with committed() as db:
        video = db.get(Video, video_id)
        assert video.thumbnail_key and storage.exists(video.thumbnail_key)


def test_only_a_sansale_video_has_a_designed_cover(storage):
    from types import SimpleNamespace

    storage.save_bytes("t/thumb.jpg", picture("red"))
    other = SimpleNamespace(kind="topic", thumbnail_key="t/thumb.jpg")
    assert sansale_render.cover_bytes(storage, other) is None
    nothing = SimpleNamespace(kind="sansale-buildpc", thumbnail_key=None)
    assert sansale_render.cover_bytes(storage, nothing) is None


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


def made(an, db, kind="sansale-buildpc", episode=BUILD):
    from conftest import first_topic

    body = {"topic": "", "knowledge_topic_id": first_topic(db).id, "kind": kind, "episode": episode}
    response = an.post("/api/videos", json=body)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_dai_anh_khac_replaces_the_thumbnail_with_a_9_16_jpeg(an, db, storage):
    video_id = made(an, db)
    sent = picture("blue", size=(800, 800), kind="PNG")
    response = an.post(f"/api/sansale-cover/{video_id}", files={"file": ("a.png", sent, "image/png")})
    assert response.status_code == 200, response.text
    db.expire_all()
    key = db.get(Video, video_id).thumbnail_key
    with Image.open(io.BytesIO(storage.path(key).read_bytes())) as saved:
        assert saved.format == "JPEG" and saved.size == (1080, 1920)
    again = an.post(f"/api/sansale-cover/{video_id}", files={"file": ("b.png", sent, "image/png")})
    assert again.status_code == 200
    db.expire_all()
    assert not storage.exists(key)  # the old file goes


def test_a_file_that_is_not_a_picture_is_refused(an, db):
    video_id = made(an, db)
    response = an.post(f"/api/sansale-cover/{video_id}", files={"file": ("a.png", b"not a picture", "image/png")})
    assert response.status_code == 415


def test_a_video_that_is_not_sansale_has_no_cover_to_change(an, db):
    from conftest import first_topic

    owner = db.scalar(select(User.id))
    video = Video(topic="x", knowledge_topic_id=first_topic(db).id, created_by_id=owner)
    db.add(video)
    db.commit()
    response = an.post(f"/api/sansale-cover/{video.id}", files={"file": ("a.png", picture("red"), "image/png")})
    assert response.status_code == 409
