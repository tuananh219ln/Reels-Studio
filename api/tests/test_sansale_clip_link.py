"""'Clip từ link' (routes_sansale.clip_link): a TikTok link or a link to a video file is fetched by the server and sent back,
for the page to cut. The download itself (remote_media) is replaced: it needs the network."""

from pathlib import Path

import pytest
from conftest import first_topic, login, make_user
from sqlalchemy import select
from test_sansale import BUILD

from reels_api import remote_media
from reels_api.models import User, Video


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


def made(an, db) -> int:
    body = {"topic": "", "knowledge_topic_id": first_topic(db).id, "kind": "sansale-buildpc", "episode": BUILD}
    response = an.post("/api/videos", json=body)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def fake_download(monkeypatch, result):
    seen: dict = {}

    def download(url, folder):
        seen["url"], seen["folder"] = url, Path(folder)
        if isinstance(result, Exception):
            raise result
        clip = Path(folder) / "linked.mp4"
        clip.write_bytes(b"\x00\x00\x00\x18ftypmp42 fake video")
        return remote_media.Media(clip=clip) if result == "clip" else remote_media.Media(photo=(b"x", "jpg"))

    monkeypatch.setattr(remote_media, "download", download)
    return seen


def test_a_link_comes_back_as_the_video_file_and_nothing_is_kept(an, db, monkeypatch):
    seen = fake_download(monkeypatch, "clip")
    response = an.post(f"/api/sansale/{made(an, db)}/clip-link", json={"url": " https://www.tiktok.com/@a/video/1 "})
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "video/mp4"
    assert response.content.endswith(b"fake video")
    assert seen["url"] == "https://www.tiktok.com/@a/video/1"
    assert not seen["folder"].exists()  # the download folder is removed once the answer is sent


def test_a_link_that_cannot_be_fetched_says_why(an, db, monkeypatch):
    seen = fake_download(monkeypatch, remote_media.RemoteMediaError("Không tải được video TikTok này"))
    response = an.post(f"/api/sansale/{made(an, db)}/clip-link", json={"url": "https://www.tiktok.com/@a/video/1"})
    assert response.status_code == 422
    assert response.json()["message"] == "Không tải được video TikTok này"
    assert not seen["folder"].exists()


def test_a_link_to_a_photo_is_not_a_clip(an, db, monkeypatch):
    fake_download(monkeypatch, "photo")
    response = an.post(f"/api/sansale/{made(an, db)}/clip-link", json={"url": "https://example.com/a.jpg"})
    assert response.status_code == 422


def test_an_empty_link_and_a_video_that_is_not_sansale_are_refused(an, db):
    assert an.post(f"/api/sansale/{made(an, db)}/clip-link", json={"url": "  "}).status_code == 422
    video = Video(topic="x", knowledge_topic_id=first_topic(db).id, created_by_id=db.scalar(select(User.id)))
    db.add(video)
    db.commit()
    assert an.post(f"/api/sansale/{video.id}/clip-link", json={"url": "https://example.com/a.mp4"}).status_code == 409
