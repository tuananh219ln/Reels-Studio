"""Claude writes the narration of a "Săn Sale Build PC" episode (buildpc_script.py, jobs.write_buildpc_voices). No real
Claude call is made: the job gets the answer through its injected `call`."""

import json

import pytest
from conftest import first_topic, login, make_user
from fake_services import buildpc_json
from sqlalchemy import select
from test_buildpc import EPISODE, SERIES
from test_buildpc_config import _ready, make_episode

from reels_api import buildpc, buildpc_script, jobs
from reels_api.claude import ScriptOutputError
from reels_api.models import Job, Scene, Video


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


def make(an, db, **extra) -> Video:
    body = {
        "topic": "",
        "knowledge_topic_id": first_topic(db).id,
        "video_mode": "buildpc",
        "episode": {**EPISODE, "series": SERIES},
        **extra,
    }
    response = an.post("/api/videos", json=body)
    assert response.status_code in (200, 201), response.text
    return db.get(Video, response.json()["id"])


def scene_ids(video: Video) -> list[str]:
    return [s["id"] for s in video.buildpc["scenes"]]


def answer(ids: list[str], **change) -> str:
    data = {
        "voices": {i: f"Lời đọc {i}." for i in ids},
        "caption": "🔥 SĂN SALE BUILD PC | TẬP 03\n\n#sansale #buildpc",
        "hashtags": ["#Shopee"],
        "titles": ["Một", "Hai", "Ba", "Bốn"],
    }
    return json.dumps({**data, **change}, ensure_ascii=False)


def run(db, video, replies: list[str]):
    prompts = []

    def call(prompt: str, label: str) -> str:
        prompts.append(prompt)
        return replies.pop(0)

    job = db.scalar(select(Job).where(Job.video_id == video.id, Job.kind == "script"))
    jobs.write_buildpc_voices(db, job, video, call)
    return job, prompts


def test_the_facts_give_prices_with_their_spoken_form_and_leave_out_what_was_not_given():
    episode = buildpc.check_episode({**EPISODE, "series": SERIES})
    text = buildpc_script.facts(episode)
    assert buildpc.money(episode["deal"]["price"]) in text
    assert buildpc.spoken_price(episode["deal"]["price"]) in text
    assert "Lý do mình chọn" not in text and "Bộ PC:" not in text

    noted = buildpc.check_episode(
        {**EPISODE, "series": SERIES, "reason": "Hợp với bo mạch đã mua", "context": {"name": "Cấu hình 1"}}
    )
    text = buildpc_script.facts(noted)
    assert "Lý do mình chọn (nhu cầu): Hợp với bo mạch đã mua" in text and "Bộ PC: Cấu hình 1" in text


def test_the_prompt_has_the_facts_the_scenes_the_banned_words_and_the_fixed_format():
    episode = buildpc.check_episode({**EPISODE, "series": SERIES})
    prompt = buildpc_script.build_prompt(episode, ["siêu phẩm"])
    ids = [s["id"] for s in buildpc.scene_plan(episode)]
    assert "KỊCH BẢN SĂN SALE BUILD PC" in prompt and "[Thông tin tập]" not in prompt
    assert all(f"- {i}: " in prompt for i in ids)
    assert '"siêu phẩm"' in prompt and "ĐỊNH DẠNG ĐẦU RA" in prompt


def test_an_answer_is_read_into_a_narration_per_scene_a_caption_hashtags_and_titles():
    ids = ["intro", "product"]
    written = buildpc_script.parse(answer(ids, caption="Caption\n\n#a #b"), ids)
    assert written.voices == {"intro": "Lời đọc intro.", "product": "Lời đọc product."}
    assert written.caption == "Caption" and written.hashtags[0] == "#Shopee" and {"#a", "#b"} <= set(written.hashtags)
    assert len(written.titles) == 3


@pytest.mark.parametrize(
    "raw",
    [
        "không có json",
        json.dumps({"voices": ["x"]}),
        json.dumps({"voices": {"intro": "ok"}}),  # the "product" scene has none
        json.dumps({"voices": {"intro": "ok", "product": "Giá [giá deal] thôi"}}),
        json.dumps({"voices": {"intro": "ok", "product": "từ " * 500}}),
    ],
)
def test_an_unusable_answer_is_refused(raw):
    with pytest.raises(ScriptOutputError):
        buildpc_script.parse(raw, ["intro", "product"])


def test_the_fake_answer_fits_the_scenes_of_the_prompt():
    episode = buildpc.check_episode({**EPISODE, "series": SERIES})
    ids = [s["id"] for s in buildpc.scene_plan(episode)]
    prompt = buildpc_script.build_prompt(episode, [])
    assert set(buildpc_json(prompt)["voices"]) == set(ids)
    buildpc_script.parse(json.dumps(buildpc_json(prompt)), ids)


def test_asking_for_the_ai_queues_a_script_job_and_asking_for_none_queues_nothing(an, db):
    with_ai = make(an, db, ai_script=True)
    assert db.scalar(select(Job.kind).where(Job.video_id == with_ai.id)) == "script"
    assert with_ai.has_script is True  # the template's narration is there from the start
    plain = make(an, db)
    assert db.scalar(select(Job).where(Job.video_id == plain.id)) is None


def test_the_job_replaces_the_narration_and_the_caption_and_keeps_the_rest(an, db):
    video = make(an, db, ai_script=True)
    before = {s.id: (s.text, s.seconds) for s in db.scalars(select(Scene).where(Scene.video_id == video.id))}
    job, prompts = run(db, video, [answer(scene_ids(video))])
    assert len(prompts) == 1
    db.refresh(video)
    for item in video.buildpc["scenes"]:
        scene = db.get(Scene, item["scene_id"])
        assert scene.voice_text == f"Lời đọc {item['id']}."
        assert (scene.text, scene.seconds) == before[scene.id]
    assert video.caption.startswith("🔥 SĂN SALE") and video.title_options == ["Một", "Hai", "Ba"]
    assert video.buildpc["written"] is True


def test_a_retried_job_makes_no_second_call(an, db):
    video = make(an, db, ai_script=True)
    run(db, video, [answer(scene_ids(video))])
    _, prompts = run(db, video, [])
    assert prompts == []


def test_an_unusable_answer_is_asked_once_more_then_fails_and_keeps_the_template_narration(an, db):
    video = make(an, db, ai_script=True)
    template = {s.id: s.voice_text for s in db.scalars(select(Scene).where(Scene.video_id == video.id))}
    with pytest.raises(jobs.JobFailure) as err:
        run(db, video, ["không phải json", "vẫn không phải json"])
    assert "không đúng định dạng" in str(err.value.args[0])
    db.refresh(video)
    assert not video.buildpc.get("written")
    assert {s.id: s.voice_text for s in db.scalars(select(Scene).where(Scene.video_id == video.id))} == template
    # The second answer being good is enough.
    video2 = make(an, db, ai_script=True)
    run(db, video2, ["không phải json", answer(scene_ids(video2))])
    db.refresh(video2)
    assert video2.buildpc["written"] is True


def test_an_episode_of_a_configuration_part_brings_its_series_and_context_into_the_facts(an, db):
    _, _, slot = _ready(an, db)
    response = make_episode(an, slot["id"], ai_script=True)
    assert response.status_code == 201, response.text
    video = db.get(Video, response.json()["id"])
    assert video.buildpc["context"] == {"name": "Cấu hình 1", "platform": "AMD AM5 · DDR5", "purpose": "Game + edit"}
    text = buildpc_script.facts(video.buildpc)
    assert "Bộ PC: Cấu hình 1" in text and "Nền tảng: AMD AM5 · DDR5" in text and "Ngân sách cả bộ:" in text
    assert "Các món còn lại: MAINBOARD, " in text
    job, prompts = run(db, video, [answer(scene_ids(video))])
    assert "Cấu hình 1" in prompts[0]
