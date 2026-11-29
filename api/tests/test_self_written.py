""" "Tự viết" with "Đọc:" and "Tìm:" for every scene, "Import .txt", the optional AI split and the MCP tools
(docs/decisions/2026-11-29-self-written-script.md). The parser itself is in test_script_text.py."""

import json

import pytest
from conftest import first_topic, login, make_user
from fake_services import split_json
from sqlalchemy import func, select
from test_mcp import call, grant, mcp_client, payload  # noqa: F401  (mcp_client is a fixture)
from worker_helpers import add_user, committed, job_row  # noqa: F401  (committed is a fixture)

from reels_api import jobs, outro
from reels_api.models import Job, Scene, Video
from reels_api.storage import DirectoryStorage

TITLE = "Lá hẹ dùng đúng, *tốt từ tim đến xương*\nĐọc: Lá hẹ mà dùng đúng thì tốt.\nTìm: lá hẹ tươi, garlic chives"
RAW = "lá hẹ mà dùng đúng thì tốt\nhẹ nấu nghêu bổ mắt"


def dishes(count: int, last_voice: str = "") -> str:
    blocks = [f"{n}. MÓN {n}\n*Ngon*\nĐọc: Món số {n}.\nTìm: món {n}, dish {n}" for n in range(1, count + 1)]
    return "\n\n".join(blocks) + (f"\nĐọc: {last_voice}" if last_voice else "")


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


def scenes_of(db, video_id) -> list[Scene]:
    db.expire_all()
    return list(
        db.scalars(select(Scene).where(Scene.video_id == video_id).order_by(Scene.is_title.desc(), Scene.position))
    )


def create(an, db, **body):
    return an.post("/api/videos", json={"knowledge_topic_id": first_topic(db).id, "mode": "manual", **body})


def test_every_scene_gets_its_text_narration_and_keywords(an, db):
    reply = create(an, db, topic=TITLE, script=dishes(2), source_note="  16M views ｜ Lá hẹ  ")
    assert reply.status_code == 201, reply.json()
    video = reply.json()
    assert video["topic"] == "Lá hẹ dùng đúng, *tốt từ tim đến xương*"
    assert video["source_note"] == "16M views ｜ Lá hẹ"
    title, first, _ = scenes_of(db, video["id"])
    assert (title.text, title.voice_text, title.keywords) == (
        "Lá hẹ dùng đúng, *tốt từ tim đến xương*",
        "Lá hẹ mà dùng đúng thì tốt.",
        ["lá hẹ tươi", "garlic chives"],
    )
    assert (first.text, first.voice_text, first.keywords) == ("1. MÓN 1\n*Ngon*", "Món số 1.", ["món 1", "dish 1"])


def test_a_sixth_dish_with_the_call_in_its_narration_stays_before_the_outro(an, db):
    group = first_topic(db)
    group.outro_cta = True
    db.flush()
    video = create(an, db, topic="Lá hẹ", script=dishes(6, "Nhớ lưu lại và chia sẻ nhé!")).json()
    _, *scenes = scenes_of(db, video["id"])
    assert len(scenes) == 7 and outro.is_outro(scenes[-1])
    assert scenes[5].text == "6. MÓN 6\n*Ngon*" and scenes[5].voice_text.endswith("chia sẻ nhé!")


def test_twelve_scenes_are_made_and_thirteen_refused(an, db):
    assert create(an, db, topic="x", script=dishes(13)).json()["message"] == "Kịch bản có 13 cảnh, tối đa 12"
    assert db.scalar(select(Video)) is None
    video = create(an, db, topic="x", script=dishes(12)).json()
    assert len(scenes_of(db, video["id"])) == 13


def test_the_preview_parses_as_the_video_would_and_saves_nothing(an, db):
    group = first_topic(db).id
    body = {"topic": TITLE, "script": dishes(13), "knowledge_topic_id": group}
    found = an.post("/api/video-scripts/preview", json=body).json()
    assert (found["scene_count"], found["error"]) == (13, "Kịch bản có 13 cảnh, tối đa 12")
    assert found["title"]["voice"] == "Lá hẹ mà dùng đúng thì tốt."
    assert "Có 13 cảnh nội dung, công thức kênh là 5–7 cảnh" in found["warnings"]
    assert found["seconds"] > 0
    assert db.scalar(select(Video)) is None


def upload(an, name: str, data: bytes):
    return an.post("/api/video-scripts/import", files={"file": (name, data, "text/plain")})


def test_a_formatted_file_fills_both_boxes_with_no_ai_call(an, db):
    data = ("﻿" + TITLE + "\n\n" + dishes(2)).replace("\n", "\r\n").encode("utf-8")
    found = upload(an, "16M views ｜ Lá hẹ.txt", data).json()
    assert (found["name"], found["formatted"]) == ("16M views ｜ Lá hẹ", True)
    assert found["topic"] == TITLE and found["script"] == dishes(2)
    assert db.scalar(select(Job)) is None


def test_a_raw_file_comes_back_whole(an):
    found = upload(an, "raw.TXT", RAW.encode()).json()
    assert (found["formatted"], found["text"], found["topic"], found["script"]) == (False, RAW, "", "")


@pytest.mark.parametrize(
    ("name", "data", "status", "message"),
    [
        ("kich-ban.docx", b"x", 422, "Chỉ nhận file .txt"),
        ("to.txt", b"a" * (50 * 1024 + 1), 413, "File lớn quá, tối đa 50 KB"),
        ("ansi.txt", "lá hẹ".encode("utf-16"), 422, "File phải là chữ UTF-8: hãy lưu lại file với bảng mã UTF-8"),
        ("trong.txt", b" \n ", 422, "File trống"),
    ],
)
def test_a_file_that_is_not_a_small_utf8_txt_is_refused_with_the_reason(an, name, data, status, message):
    reply = upload(an, name, data)
    assert (reply.status_code, reply.json()["message"]) == (status, message)


def test_a_split_queues_one_job_at_a_time_and_makes_no_video(an, db, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-claude-key")
    body = {"text": RAW, "knowledge_topic_id": first_topic(db).id}
    queued = an.post("/api/video-scripts/split", json=body)
    assert queued.status_code == 201, queued.json()
    again = an.post("/api/video-scripts/split", json=body)
    assert (again.status_code, again.json()["message"]) == (409, "Bạn đang có một file chờ AI chia cảnh")
    job_id = queued.json()["id"]
    assert an.get(f"/api/video-scripts/split/{job_id}").json()["status"] == "queued"
    [row] = an.get("/api/jobs").json()
    assert (row["kind_label"], row["video_title"]) == ("AI chia cảnh từ lời đọc", "Tạo video Tự viết · Sức khỏe")
    assert an.post(f"/api/jobs/{job_id}/cancel").json() == {"id": job_id, "status": "cancelled"}
    assert db.scalar(select(Video)) is None


def test_without_an_ai_key_the_split_says_so_and_queues_nothing(an, db):
    reply = an.post("/api/video-scripts/split", json={"text": RAW, "knowledge_topic_id": first_topic(db).id})
    assert reply.status_code == 409 and "API key" in reply.json()["message"]
    assert db.scalar(select(Job)) is None


def run_split(factory, tmp_path, llm) -> Job:
    user = add_user(factory)
    with factory() as db:
        job = Job(
            knowledge_topic_id=first_topic(db).id,
            kind="script_split",
            status="running",
            created_by_id=user.id,
            params={"text": RAW},
        )
        db.add(job)
        db.commit()
    jobs.run_job(job.id, factory, DirectoryStorage(tmp_path / "storage"), llm)
    return job_row(factory, job.id)


def test_the_split_job_keeps_the_two_boxes_on_the_job(committed, tmp_path):  # noqa: F811
    job = run_split(committed, tmp_path, lambda prompt, label: json.dumps(split_json(prompt), ensure_ascii=False))
    assert (job.status, job.claude_calls) == ("done", 1)
    result = job.params["result"]
    assert result["topic"].startswith("Chia *tự động*\nĐọc: lá hẹ mà dùng đúng thì tốt")
    assert "Đọc: hẹ nấu nghêu bổ mắt" in result["script"]
    assert result["warnings"] == ["Không chắc một từ, hãy nghe lại"]
    with committed() as db:
        assert db.scalar(select(func.count()).select_from(Video)) == 0


def test_an_unusable_split_answer_is_asked_again_once_then_fails(committed, tmp_path):  # noqa: F811
    job = run_split(committed, tmp_path, lambda prompt, label: "không có JSON")
    assert (job.status, job.claude_calls) == ("failed", 2)
    assert "không đúng định dạng" in job.error and "result" not in job.params


# --- MCP ---


def made_by(client, token, **arguments) -> dict:
    result = call(client, token, "create_video_from_script", **arguments)
    assert not result.get("isError"), result
    return payload(result)


def test_the_assistant_makes_a_video_scene_by_scene_without_the_apps_ai(mcp_client, db):  # noqa: F811
    _, _, tokens, _ = grant(mcp_client, db)
    token = tokens["access_token"]
    title = {"text": "Lá hẹ *tốt*", "read": "Lá hẹ tốt lắm.", "keywords": ["lá hẹ"]}
    scenes = [{"text": f"{n}. MÓN {n}", "read": f"Món {n}.", "keywords": [f"món {n}"]} for n in range(1, 7)]
    made = made_by(mcp_client, token, group_name="sức khỏe", title_scene=title, scenes=scenes, source_note="Lá hẹ.txt")
    assert made["video_id"] == made["id"] and made["url"].endswith(f"/videos/{made['id']}")
    assert made["scene_count"] == 6 and made["estimated_seconds"] > 0 and made["script_warnings"]
    assert made["source_note"] == "Lá hẹ.txt"
    written = scenes_of(db, made["id"])
    assert (written[0].voice_text, written[0].keywords, written[6].text) == ("Lá hẹ tốt lắm.", ["lá hẹ"], "6. MÓN 6")
    assert db.scalar(select(Job)) is None


def test_a_whole_script_over_mcp_takes_its_first_block_as_the_title_and_refuses_thirteen(mcp_client, db):  # noqa: F811
    _, _, tokens, _ = grant(mcp_client, db)
    token, group = tokens["access_token"], first_topic(db).id
    refused = call(
        mcp_client, token, "create_video_from_script", knowledge_topic_id=group, script=TITLE + "\n\n" + dishes(13)
    )
    assert refused["isError"] and "Kịch bản có 13 cảnh, tối đa 12" in refused["content"][0]["text"]
    assert db.scalar(select(Video)) is None
    made = made_by(mcp_client, token, knowledge_topic_id=group, script=TITLE + "\n\n" + dishes(2))
    title, first, second = scenes_of(db, made["id"])
    assert title.voice_text == "Lá hẹ mà dùng đúng thì tốt." and second.keywords == ["món 2", "dish 2"]


def test_update_scene_addresses_a_scene_by_its_place_and_writes_only_what_is_sent(mcp_client, db):  # noqa: F811
    _, _, tokens, _ = grant(mcp_client, db)
    token = tokens["access_token"]
    made = made_by(mcp_client, token, knowledge_topic_id=first_topic(db).id, script=TITLE + "\n\n" + dishes(2))
    edited = call(mcp_client, token, "update_scene", video_id=made["id"], scene_index=2, keywords=["hẹ"])
    assert not edited.get("isError"), edited
    edited = call(mcp_client, token, "update_scene", video_id=made["id"], scene_index=0, voice_text="Câu mới.")
    assert not edited.get("isError"), edited
    title, _, second = scenes_of(db, made["id"])
    assert (second.keywords, second.voice_text, title.voice_text) == (["hẹ"], "Món số 2.", "Câu mới.")
    assert call(mcp_client, token, "update_scene", video_id=made["id"], scene_index=3, text="x")["isError"]
