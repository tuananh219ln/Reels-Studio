"""Phrase starts measured on a narration (audio_cues) and the features scene that follows them."""

from reels_api import audio_cues, buildpc, buildpc_scenes

# FFmpeg's silencedetect log for a 6 s file: a pause after each of the first two phrases, and a silent tail.
LOG = """
[silencedetect @ 0x1] silence_start: 1.52
[silencedetect @ 0x1] silence_end: 1.98 | silence_duration: 0.46
[silencedetect @ 0x1] silence_start: 3.4
[silencedetect @ 0x1] silence_end: 3.9 | silence_duration: 0.5
[silencedetect @ 0x1] silence_start: 5.7
"""


def test_phrases_cut_at_punctuation():
    assert audio_cues.phrases("Điểm đáng chú ý: ép xung, RGB.") == ["Điểm đáng chú ý", "ép xung", "RGB"]
    assert audio_cues.phrases("") == []


def test_speech_starts_skip_the_silent_tail():
    assert audio_cues.speech_starts(LOG, 6.0) == [0.0, 1.98, 3.9]


def test_a_leading_silence_moves_the_first_start():
    log = "silence_start: 0\nsilence_end: 0.3 | silence_duration: 0.3\nsilence_start: 2.0\nsilence_end: 2.4 | x"
    assert audio_cues.speech_starts(log, 5.0) == [0.3, 2.4]


def test_one_pause_per_phrase_gives_the_starts():
    assert audio_cues.phrase_starts("a, b, c.", 6.0, [0.0, 1.98, 3.9]) == [0.0, 1.98, 3.9]


def test_other_counts_spread_the_starts_by_text_length():
    starts = audio_cues.phrase_starts("aaaa, bb, cccccc.", 12.0, [0.0, 5.0])
    assert starts == [0.0, 4.0, 6.0]  # 4, 2 and 6 characters over 12 s
    assert audio_cues.phrase_starts("aaaa, bb", 6.0, None) == [0.0, 4.0]


def test_a_failed_measure_still_answers_one_start_per_phrase():
    assert len(audio_cues.phrase_starts("a, b, c, d.", 8.0, None)) == 4


def test_feature_starts_follow_the_cues_and_fall_back_to_equal_shares():
    dur = 0.5
    assert buildpc.feature_starts(3, 9.0, dur, [0.0, 3.4, 6.1]) == [0.0, 3.25, 5.95]
    equal = [0.0, 3.0, 6.0]
    assert buildpc.feature_starts(3, 9.0, dur, None) == equal
    assert buildpc.feature_starts(3, 9.0, dur, [0.0, 3.4]) == equal  # wrong length
    assert buildpc.feature_starts(3, 9.0, dur, [0.0, 6.0, 3.0]) == equal  # out of order
    assert buildpc.feature_starts(3, 9.0, dur, [0.0, 3.4, 8.8]) == equal  # leaves the last too little time


def test_feature_cues_take_the_lead_phrase_off():
    assert buildpc_scenes.feature_cues(3, [0.0, 1.0, 2.0, 3.0]) == [1.0, 2.0, 3.0]
    assert buildpc_scenes.feature_cues(3, [1.0, 2.0, 3.0]) == [1.0, 2.0, 3.0]
    assert buildpc_scenes.feature_cues(3, [1.0]) is None
    assert buildpc_scenes.feature_cues(3, None) is None


def test_the_features_scene_begins_each_feature_at_its_cue():
    episode = buildpc.check_episode(
        {
            "episode": 2,
            "part": "gpu",
            "product": {"brand": "x", "name": "y"},
            "reference_prices": [3_000_000],
            "deal": {"price": 2_000_000, "saving_text": "Rẻ hơn"},
            "features": [{"title": "A", "sub": "a"}, {"title": "B", "sub": "b"}, {"title": "C", "sub": "c"}],
        }
    )
    plain = buildpc_scenes.build("features", episode, 9.0)
    cued = buildpc_scenes.build("features", episode, 9.0, cues=[0.0, 2.0, 4.5, 6.8])
    assert plain != cued
    assert all(f",{at});" in cued for at in (1.85, 4.35, 6.65))  # each 0.15 s before its word
    assert [at for _, at in buildpc_scenes.sfx("features", episode, 9.0, [0.0, 2.0, 4.5, 6.8])] == [2.35, 4.85, 7.15]
