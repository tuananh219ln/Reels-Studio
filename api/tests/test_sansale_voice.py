"""The voice and the music of a "Săn Sale" video (sansale_voice.py, docs/decisions/2026-12-07-sansale-voice-music.md): what is
read, how long each scene lasts, the lines made one at a time (VieNeu and ElevenLabs are the fake services), the voice that takes
over when the chosen one fails, and a video with no voice staying what it was."""

import pytest
from conftest import first_topic, needs_ffmpeg
from fake_services import VIENEU_KEY
from test_mcp import call, grant, mcp_client, payload  # noqa: F401  (mcp_client is a fixture)
from test_sansale import BUILD, REVIEW_READY
from test_sansale_render import queue, remotion  # noqa: F401  (remotion is a fixture)
from worker_helpers import committed, job_row  # noqa: F401  (committed is a fixture)

from reels_api import jobs, sansale, sansale_voice, source_keys
from reels_api.models import Video

EPISODE = sansale.check_episode(BUILD, "sansale-buildpc")


def with_voice(**voice) -> dict:
    return sansale.check_episode({**BUILD, "voice": {"on": True, **voice}}, "sansale-buildpc")


def test_every_scene_with_a_caption_is_a_line_and_a_typed_line_replaces_the_caption_for_the_voice_only():
    episode = with_voice(lines={"price": "hai củ chín"})
    lines = sansale_voice.lines_of(episode)
    assert [line["key"] for line in lines] == ["hook", "product", "price", "outro"]
    price = lines[2]
    assert (price["caption"], price["text"]) == ("Ba", "hai củ chín")
    assert lines[0]["text"] == lines[0]["caption"] == "Một"


def test_a_scene_with_no_text_is_not_read():
    episode = sansale.check_episode(
        {**BUILD, "captions": ["Một", "", "Ba", "Bốn"], "voice": {"on": True}}, "sansale-buildpc", draft=True
    )
    assert [line["key"] for line in sansale_voice.lines_of(episode)] == ["hook", "price", "outro"]


def test_a_voice_that_is_off_and_empty_is_not_stored_and_an_unknown_line_is_refused():
    assert "voice" not in sansale.check_episode({**BUILD, "voice": {"on": False, "lines": {}}}, "sansale-buildpc")
    with pytest.raises(sansale.ApiError):
        sansale.check_episode({**BUILD, "voice": {"on": True, "lines": {"nope": "x"}}}, "sansale-buildpc")


def test_without_a_voice_every_scene_keeps_its_fixed_length():
    plan = sansale_voice.timeline(EPISODE)
    assert (plan["hook"], plan["product"], plan["price"], plan["outro"], plan["total"]) == (77, 103, 120, 150, 450)
    assert sansale_voice.timeline(EPISODE, {})["total"] == 450


def test_a_scene_lasts_the_longer_of_its_own_length_and_the_audio_plus_four_tenths():
    plan = sansale_voice.timeline(EPISODE, {"hook": 1.0, "product": 5.0, "outro": 5.0})
    assert plan["hook"] == 77  # 1.4 s is shorter than the scene's own 77 frames
    assert plan["product"] == 162  # 5.4 s
    assert plan["price"] == 120 and plan["outro"] == 162
    assert plan["total"] == 77 + 162 + 120 + 162


def test_the_scenes_after_the_price_follow_their_audio_too():
    episode = sansale.check_episode(
        {
            **BUILD,
            "features": [{"label": "Wi-Fi", "caption": "Có sẵn wifi"}],
            "fit": {"tags": ["BUILD PC"], "note": "", "caption": "Hợp build mới"},
            "voice": {"on": True},
        },
        "sansale-buildpc",
    )
    plan = sansale_voice.timeline(episode, {"f1": 6.0, "fit": 1.0})
    assert [item["frames"] for item in plan["extras"]] == [192, 90]


def test_the_captions_words_take_their_seconds_from_the_spoken_words():
    spoken = [
        {"text": "hai", "start": 0.0, "end": 0.5},
        {"text": "củ", "start": 0.5, "end": 0.9},
        {"text": "chín", "start": 0.9, "end": 1.6},
    ]
    assert sansale_voice.caption_times(spoken, "2,9 triệu") == [[0.0, 0.7], [0.7, 1.6]]
    assert sansale_voice.caption_times(spoken, "") == [] and sansale_voice.caption_times([], "một") == []


def test_words_with_no_service_timings_are_spread_over_the_voiced_span_longer_words_taking_more():
    words = sansale_voice.estimated_words("Giá chỉ hai củ bảy", 0.2, 2.0)
    assert [word["text"] for word in words] == ["Giá", "chỉ", "hai", "củ", "bảy"]
    assert words[0]["start"] == 0.2 and words[-1]["end"] == pytest.approx(2.0, abs=0.01)
    assert all(a["end"] == b["start"] for a, b in zip(words, words[1:], strict=False))


def test_a_video_with_no_voice_and_no_music_keeps_the_fingerprint_it_had():
    plain = sansale.signature(EPISODE, "sansale-buildpc")
    assert (
        sansale.signature(EPISODE, "sansale-buildpc", None)
        == plain
        == sansale.signature(EPISODE, "sansale-buildpc", {})
    )
    # A voice that is off leaves its lines out; turned on, or with music chosen, the video is out of date.
    off = sansale.check_episode({**BUILD, "voice": {"on": False, "lines": {"hook": "x"}}}, "sansale-buildpc")
    assert sansale.signature(off, "sansale-buildpc") == plain
    assert sansale.signature(with_voice(), "sansale-buildpc") != plain
    assert sansale.signature(EPISODE, "sansale-buildpc", {"music": ["k", 25, 0]}) != plain


def test_the_voice_lines_change_one_at_a_time():
    old = {**EPISODE, "voice": {"on": True, "lines": {"hook": "a", "price": "b"}}}
    new = sansale.merged(old, {"voice": {"lines": {"price": "c"}}})
    assert new["voice"] == {"on": True, "lines": {"hook": "a", "price": "c"}}


def voiced_video(committed, storage, **voice):  # noqa: F811
    video_id, job_id = queue(committed, storage)
    with committed() as db:
        video = db.get(Video, video_id)
        episode = sansale.check_episode({**video.sansale["episode"], "voice": {"on": True, **voice}}, video.kind)
        video.sansale = {**video.sansale, "episode": episode}
        source_keys.save(db, "vieneu", VIENEU_KEY, video.created_by_id)
        db.commit()
    return video_id, job_id


@needs_ffmpeg
def test_the_render_reads_each_line_with_the_series_voice_and_gives_the_template_its_timing(
    committed, storage, remotion, fakes
):  # noqa: F811
    video_id, job_id = voiced_video(committed, storage, lines={"price": "hai củ chín"})
    jobs.run_job(job_id, committed, storage)
    assert job_row(committed, job_id).status == "done", job_row(committed, job_id).error_detail
    assert [(r["voice"], r["input"]) for r in fakes.vieneu_requests] == [
        ("Trí Phương", "Một"),
        ("Trí Phương", "Hai"),
        ("Trí Phương", "hai củ chín"),
        ("Trí Phương", "Bốn"),
    ]
    props = remotion["props"]["ep"]
    assert [clip["key"] for clip in props["voiceClips"]] == ["hook", "product", "price", "outro"]
    assert props["timing"]["hook"] >= 77 and "voice" not in props
    assert props["music"]["file"] == "beat.wav" and 0 < props["music"]["duck"] <= props["music"]["volume"]
    assert remotion["public"] != [] and list((remotion["root"] / "sansale" / "public").iterdir()) == []
    with committed() as db:
        video = db.get(Video, video_id)
        assert video.sansale["rendered"] == sansale.signature(
            video.sansale["episode"], video.kind, sansale_voice.sound_state(video)
        )


@needs_ffmpeg
def test_a_second_render_pays_for_nothing_and_a_changed_line_makes_only_that_line_again(
    committed, storage, remotion, fakes
):  # noqa: F811
    video_id, job_id = voiced_video(committed, storage)
    jobs.run_job(job_id, committed, storage)
    assert len(fakes.vieneu_requests) == 4
    with committed() as db:
        video = db.get(Video, video_id)
        episode = sansale.merged(video.sansale["episode"], {"voice": {"lines": {"product": "Hai nữa"}}})
        video.sansale = {**video.sansale, "episode": sansale.check_episode(episode, video.kind)}
        db.commit()
        assert [line["key"] for line in sansale_voice.lines_to_make(video, video.sansale["episode"])] == ["product"]
        assert sansale_voice.cost(video, video.sansale["episode"])["characters"] == len("Hai nữa")
        sansale_voice.make(db, video, storage)
    assert [r["input"] for r in fakes.vieneu_requests[4:]] == ["Hai nữa"]


@needs_ffmpeg
def test_a_chosen_elevenlabs_voice_that_fails_is_replaced_by_the_series_voice_and_the_page_says_so(
    committed, storage, remotion, fakes
):  # noqa: F811
    video_id, job_id = voiced_video(committed, storage)
    with committed() as db:
        video = db.get(Video, video_id)
        video.options = {**(video.options or {}), "voice_id": "pNInz6obpgDQGcFmaJgB"}
        db.commit()
    fakes.tts_mode = "quota"
    jobs.run_job(job_id, committed, storage)
    assert job_row(committed, job_id).status == "done", job_row(committed, job_id).error_detail
    assert len(fakes.vieneu_requests) == 4
    with committed() as db:
        video = db.get(Video, video_id)
        assert all(made["fallback"] for made in video.sansale["voice_made"].values())
        state = sansale_voice.page_state(video, video.sansale["episode"])
        assert all(line["made"]["fallback"] for line in state["lines"])


@needs_ffmpeg
def test_a_video_with_no_voice_renders_with_no_sound_inputs(committed, storage, remotion, fakes):  # noqa: F811
    _, job_id = queue(committed, storage)
    jobs.run_job(job_id, committed, storage)
    props = remotion["props"]["ep"]
    assert not {"timing", "voiceClips", "music"} & set(props) and fakes.vieneu_requests == []


def test_the_mcp_tool_writes_the_voice_lines_the_captions_and_the_voice(mcp_client, db):  # noqa: F811
    _, _, tokens, _ = grant(mcp_client, db)
    token = tokens["access_token"]
    response = mcp_client.post(
        "/api/videos",
        json={"topic": "", "knowledge_topic_id": first_topic(db).id, "kind": "sansale-buildpc", "episode": BUILD},
    )
    video_id = response.json()["id"]
    assert db.get(Video, video_id).options["voice_id"] == "vieneu:Trí Phương"
    done = call(
        mcp_client,
        token,
        "update_sansale_voice",
        video_id=video_id,
        enabled=True,
        lines=[{"key": "price", "voice": "hai củ chín", "caption": "2,9 triệu"}],
        voice_speed=1.05,
    )
    assert not done.get("isError"), done
    answer = payload(done)
    assert answer["voice"]["on"] is True
    assert {
        "key": "price",
        "caption": "2,9 triệu",
        "voice": "hai củ chín",
        "made_seconds": None,
        "fallback": False,
    } in answer["voice"]["lines"]
    db.expire_all()
    episode = db.get(Video, video_id).sansale["episode"]
    assert episode["captions"][2] == "2,9 triệu" and episode["voice"]["lines"] == {"price": "hai củ chín"}
    assert call(mcp_client, token, "update_sansale_voice", video_id=video_id).get("isError")


def test_the_mcp_tool_sets_the_shop_and_its_tick_for_a_review_only(mcp_client, db):  # noqa: F811
    from test_sansale import REVIEW

    _, _, tokens, _ = grant(mcp_client, db)
    token = tokens["access_token"]
    topic = first_topic(db).id
    made = mcp_client.post(
        "/api/videos", json={"topic": "", "knowledge_topic_id": topic, "kind": "sansale-review", "episode": REVIEW}
    )
    video_id = made.json()["id"]
    done = call(mcp_client, token, "update_sansale_voice", video_id=video_id, shop="Flash Titan", say_shop=True)
    assert not done.get("isError"), done
    assert payload(done)["shop"] == "Flash Titan" and payload(done)["say_shop"] is True
    db.expire_all()
    episode = db.get(Video, video_id).sansale["episode"]
    assert episode["shop"] == "Flash Titan" and episode["say_shop"] is True
    off = call(mcp_client, token, "update_sansale_voice", video_id=video_id, say_shop=False)
    assert payload(off)["say_shop"] is False
    # A Build PC episode has no shop in its words.
    build = mcp_client.post(
        "/api/videos",
        json={"topic": "", "knowledge_topic_id": topic, "kind": "sansale-buildpc", "episode": BUILD},
    )
    assert call(mcp_client, token, "update_sansale_voice", video_id=build.json()["id"], shop="X").get("isError")


def review_with_voice(**voice) -> dict:
    return sansale.check_episode({**REVIEW_READY, "voice": {"on": True, **voice}}, "sansale-review")


def test_a_review_reads_its_verdict_from_its_pros_cons_fit_and_score_before_the_closing_line():
    lines = sansale_voice.lines_of(review_with_voice())
    assert [line["key"] for line in lines][-2:] == ["verdict", "outro"]
    verdict = lines[-2]
    assert verdict["label"] == "Đánh giá" and verdict["caption"] == ""
    assert verdict["text"] == (
        "Ưu điểm: Chạy mát, Gõ êm, Pin trâu. Nhược điểm: Hơi ồn. Hợp với Game, Đồ hoạ. Mình chấm tám rưỡi trên mười."
    )
    typed = sansale_voice.lines_of(review_with_voice(lines={"verdict": "chấm tám rưỡi thôi"}))[-2]
    assert typed["text"] == "chấm tám rưỡi thôi"
    assert "verdict" not in {line["key"] for line in sansale_voice.lines_of(with_voice())}  # Build PC has none


def test_a_review_with_no_voice_is_as_long_as_before_and_its_two_last_scenes_follow_their_audio():
    episode = review_with_voice()
    plan = sansale_voice.timeline(episode)
    assert (plan["verdict"], plan["outro"]) == (118, 32)
    assert plan["verdict"] + plan["outro"] == sansale_voice.OUTRO
    spoken = sansale_voice.timeline(episode, {"verdict": 8.0, "outro": 2.0})
    assert (spoken["verdict"], spoken["outro"]) == (252, 72)  # 8.4 s and 2.4 s
    assert spoken["total"] == plan["total"] - 150 + 252 + 72
    starts = sansale_voice._starts(episode, spoken)
    assert starts["outro"] - starts["verdict"] == 252


def test_a_star_feature_is_read_in_a_scene_of_at_least_four_seconds():
    star = {**REVIEW_READY["features"][0], "star": True}
    episode = sansale.check_episode({**REVIEW_READY, "features": [star], "voice": {"on": True}}, "sansale-review")
    assert sansale_voice.timeline(episode)["extras"][0]["frames"] == sansale_voice.FEATURE_LONG


def test_the_verdict_says_how_much_a_con_matters_and_who_it_does_not_suit():
    review = {**REVIEW_READY["review"], "conLevels": ["nhẹ"], "notFit": ["Dân văn phòng"]}
    episode = sansale.check_episode({**REVIEW_READY, "review": review, "voice": {"on": True}}, "sansale-review")
    text = sansale_voice.verdict_text(episode)
    assert "Nhược điểm: Hơi ồn, mức nhẹ." in text and "Không hợp với Dân văn phòng." in text
