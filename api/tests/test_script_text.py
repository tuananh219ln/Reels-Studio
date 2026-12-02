"""The "Tự viết" format (docs/content.md): the one parser, its warnings and which closing block the outro replaces.
Pure code, no database."""

from reels_api import outro, script_split, script_text
from reels_api.script_text import ScriptScene, is_formatted, parse_script, parse_title, review, split_first_block

LA_HE = (
    "Lá hẹ dùng đúng, *tốt từ tim đến xương*\n"
    "Đọc: Lá hẹ mà dùng đúng thì tốt từ tim đến xương đấy.\n"
    "Tìm: lá hẹ tươi, bó lá hẹ, garlic chives\n"
    "\n"
    "1. HẸ NẤU NGHÊU\n"
    "*Hay hoa mắt, chóng mặt*\n"
    "Đọc: Nếu hay bị hoa mắt chóng mặt nấu hẹ với nghêu,\n"
    "Tìm: canh hẹ nấu nghêu, nghêu nấu hẹ, clam chive soup"
)


def test_a_block_has_screen_text_narration_and_keywords():
    title, scene = parse_script(LA_HE)
    assert title == ScriptScene(
        "Lá hẹ dùng đúng, *tốt từ tim đến xương*",
        "Lá hẹ mà dùng đúng thì tốt từ tim đến xương đấy.",
        ["lá hẹ tươi", "bó lá hẹ", "garlic chives"],
    )
    assert scene.text == "1. HẸ NẤU NGHÊU\n*Hay hoa mắt, chóng mặt*"
    assert scene.voice == "Nếu hay bị hoa mắt chóng mặt nấu hẹ với nghêu,"
    assert scene.keywords == ["canh hẹ nấu nghêu", "nghêu nấu hẹ", "clam chive soup"]


def test_a_bom_windows_newlines_unaccented_prefixes_and_a_blank_line_with_spaces_are_read():
    script = "﻿Một\r\n  Doc :  một câu  \r\nTim: a\r\n   \t \r\nHai\r\nđọc:hai\r\ntìm: b\r\nTìm: c"
    assert parse_script(script) == [
        ScriptScene("Một", "một câu", ["a"]),
        ScriptScene("Hai", "hai", ["b", "c"]),
    ]


def test_an_old_script_is_read_as_before_and_a_block_without_text_is_kept():
    script = "Vừng đen\n*giàu canxi*\nĐọc: Một.\nĐọc: Hai.\n\n\nĐọc: Chỉ có lời đọc.\n\nTìm: cá hồi"
    assert parse_script(script) == [
        ScriptScene("Vừng đen\n*giàu canxi*", "Một. Hai."),
        ScriptScene("", "Chỉ có lời đọc."),
        ScriptScene("", "", ["cá hồi"]),
    ]
    assert parse_script("  \n\n ") == []


def test_the_topic_box_is_one_block_whatever_its_blank_lines():
    assert parse_title("Lá hẹ\n\n*tốt*\n\nĐọc: Lá hẹ tốt.\nTìm: lá hẹ") == ScriptScene(
        "Lá hẹ\n*tốt*", "Lá hẹ tốt.", ["lá hẹ"]
    )


def test_keywords_past_the_limits_are_cut_and_said():
    long = ", ".join(f"từ khóa số {n:02d} khá dài" for n in range(12))
    (scene,) = parse_script(f"Chữ\nTìm: {long}")
    assert scene.keywords_cut and len(", ".join(scene.keywords)) <= script_text.MAX_KEYWORDS_LENGTH
    assert scene.keywords == [f"từ khóa số {n:02d} khá dài" for n in range(len(scene.keywords))]
    (many,) = parse_script("Chữ\nTìm: " + ", ".join("abcdefghijkl"))
    assert (many.keywords_cut, len(many.keywords)) == (True, script_text.MAX_KEYWORDS)
    (word,) = parse_script("Chữ\nTìm: " + "x" * 300)
    assert (word.keywords_cut, word.keywords) == (True, ["x" * script_text.MAX_KEYWORD_LENGTH])


def test_a_file_is_formatted_once_a_line_reads_aloud_and_its_first_block_is_the_title():
    assert is_formatted(LA_HE) and not is_formatted("lá hẹ mà dùng đúng\nthì tốt")
    head, rest = split_first_block(script_text.normalise("﻿" + LA_HE.replace("\n", "\r\n")))
    assert head.startswith("Lá hẹ dùng đúng") and head.endswith("garlic chives")
    assert rest.startswith("1. HẸ NẤU NGHÊU\n")
    assert split_first_block("Chỉ một khối") == ("Chỉ một khối", "")


def test_a_parsed_block_is_written_back_as_the_same_block():
    for scene in parse_script(LA_HE):
        assert parse_script(script_text.format_scene(scene)) == [scene]


def test_the_review_says_what_to_look_at_before_creating():
    title = ScriptScene("Lá hẹ", "Lá hẹ mà dùng đúng thì tốt từ tim đến xương đấy.", ["lá hẹ"])
    scene = ScriptScene("một hai ba bốn năm sáu bảy tám chín mười một", "Quá ngắn chữa khỏi.")
    found = review(title, [scene], ["chữa khỏi"], (20, 55), (5, 7))
    assert found.seconds > 0
    assert "Có 1 cảnh nội dung, công thức kênh là 5–7 cảnh" in found.warnings
    assert any(message.startswith("Độ dài ước tính") for message in found.warnings)
    assert "Cảnh 1: chữ có 11 từ, nên tối đa 10 từ" in found.warnings
    assert "Cảnh 1: lời đọc có 4 từ, nên 8–15 từ" in found.warnings
    assert "Cảnh 1: chưa có từ khóa tìm ảnh" in found.warnings
    assert "Cảnh 1: có từ cấm “chữa khỏi”" in found.warnings
    assert not [message for message in found.warnings if message.startswith("Cảnh tiêu đề")]


def test_the_outro_replaces_only_a_member_block_that_is_nothing_but_a_call_to_action():
    only = outro.is_only_call_to_action
    assert only("", "Theo dõi kênh và chia sẻ cho người thân nhé!")
    assert only("Lưu lại và theo dõi", "Lưu lại và theo dõi để xem thêm mẹo nhé")
    # The last dish with the call joined to its narration stays, as the "Tự viết" format writes it.
    assert not only("6. HẸ XÀO TRỨNG\n*Ấm bụng*", "Hẹ xào trứng giúp ấm bụng. Nhớ lưu lại và chia sẻ nhé!")
    assert not only("6. HẸ XÀO TRỨNG", "Nhớ lưu lại và chia sẻ nhé!")
    assert not only("", "Hẹ xào trứng giúp ấm bụng. Nhớ lưu lại nhé!")
    assert not only("", "")


# --- "Chia cảnh từ lời đọc" ---

SOURCE = "lá hẹ tốt cho sương khớp\nhẹ nấu nghêu bổ mắt"


def test_the_split_answer_becomes_the_two_boxes_with_every_change_to_the_narration_shown():
    answer = {
        "title": {"text": "Lá hẹ *tốt*", "voice": "Lá hẹ tốt cho xương khớp.", "keywords": ["lá hẹ", "chives"]},
        "scenes": [{"text": "1. HẸ NẤU NGHÊU\n\n*Bổ mắt*", "voice": "Hẹ nấu nghêu bổ mắt.", "keywords": ["canh hẹ"]}],
        "warnings": ["Không chắc “sương khớp” là “xương khớp”"],
    }
    result = script_split.result_of(answer, SOURCE, ["bổ mắt"])
    assert result["topic"] == "Lá hẹ *tốt*\nĐọc: Lá hẹ tốt cho xương khớp.\nTìm: lá hẹ, chives"
    assert result["script"] == "1. HẸ NẤU NGHÊU\n*Bổ mắt*\nĐọc: Hẹ nấu nghêu bổ mắt.\nTìm: canh hẹ"
    assert result["warnings"] == [
        "Không chắc “sương khớp” là “xương khớp”",
        "Có từ cấm “bổ mắt”",
        "Lời đọc khác file gốc: “sương” → “xương”",
    ]


def test_a_split_prompt_carries_the_file_the_groups_banned_words_and_its_prompt():
    prompt = script_split.prompt("Sức khỏe", "Viết cho người sau 50", ["đặc trị"], SOURCE)
    assert SOURCE in prompt and "đặc trị" in prompt and "người sau 50" in prompt
