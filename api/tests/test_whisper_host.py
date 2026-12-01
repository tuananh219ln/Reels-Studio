"""scripts/whisper_host.py, the program behind "Whisper" in "Clone video": its protocol and what it refuses. The
download and Whisper itself are stood in for: neither is installed here."""

import importlib.util
import io
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "whisper_host", Path(__file__).resolve().parents[1] / "scripts" / "whisper_host.py"
)
host = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(host)

REEL = "https://www.facebook.com/reel/1122504947327770/"


@pytest.mark.parametrize(
    "url",
    [
        None,
        "",
        "http://www.facebook.com/reel/1",
        "https://facebook.com.example.com/reel/1",
        "https://www.facebook.com@example.com/reel/1",
        "file:///C:/Windows/win.ini",
        "https://www.youtube.com/watch?v=1",
        REEL + "a" * 500,
    ],
)
def test_only_a_facebook_link_is_transcribed(tmp_path, url):
    assert host.answer({"url": url}, tmp_path, "small") == {"error": "bad_link"}


def test_the_words_come_back_and_the_sound_is_deleted(tmp_path, monkeypatch):
    saved = []

    def download(url, folder):
        sound = folder / "sound.m4a"
        sound.write_bytes(b"sound")
        saved.append(sound)
        info = {"description": "Simple foods #health", "title": "Simple foods | OldRoot", "channel": "OldRoot"}
        return sound, info | {"duration": 30.4, "view_count": 1568329}

    said = {"text": " If you feel weak, eat egg.", "start": 0.0, "end": 2.6}
    written = {"language": "en", "segments": [said, {"text": "  "}]}
    monkeypatch.setattr(host, "download_sound", download)
    monkeypatch.setattr(host, "transcribe", lambda sound, folder, model: written)

    answer = host.answer({"url": REEL}, tmp_path, "small")

    assert (answer["language"], answer["caption"]) == ("en", "Simple foods #health")
    assert answer["segments"] == ["If you feel weak, eat egg."]
    assert answer["report"] == (
        f"Link: {REEL}\nTiêu đề: Simple foods | OldRoot\nKênh: OldRoot\nThời lượng: 00:30\nLượt xem: 1.568.329\n"
        "Ngôn ngữ: Tiếng Anh\n\n===== CAPTION =====\nSimple foods #health\n\n===== LỜI ĐỌC =====\n"
        "If you feel weak, eat egg.\n\n===== LỜI ĐỌC THEO MỐC THỜI GIAN =====\n"
        "[00:00 - 00:02] If you feel weak, eat egg.\n"
    )
    assert saved and not saved[0].exists() and not saved[0].parent.exists()


@pytest.mark.parametrize(
    ("failure", "code"), [(host.Failed("download", "login required"), "download"), (OSError("boom"), "transcribe")]
)
def test_a_failure_is_answered_and_leaves_nothing(tmp_path, monkeypatch, failure, code):
    def download(url, folder):
        (folder / "sound.part").write_bytes(b"half")
        raise failure

    monkeypatch.setattr(host, "download_sound", download)

    assert host.answer({"url": REEL}, tmp_path, "small")["error"] == code
    assert list((tmp_path / "tmp").iterdir()) == []


def test_messages_are_framed_as_chrome_sends_them():
    stream = io.BytesIO()
    host.write_message(stream, {"url": REEL, "note": "chép lời"})
    stream.seek(0)
    assert host.read_message(stream) == {"url": REEL, "note": "chép lời"}
    assert host.read_message(io.BytesIO(b"")) is None
    assert host.read_message(io.BytesIO(b"\xff\xff\xff\x7f")) is None
