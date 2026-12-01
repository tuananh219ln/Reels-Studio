"""Replying to a visitor's comment as the Page (comment_replies.py, MCP "Trả lời bình luận Facebook"), against the fake
Graph API (docs/decisions/2026-12-01-comment-reply-mcp.md)."""

import threading
from datetime import timedelta

import pytest
from conftest import first_topic, make_user
from fake_services import FACEBOOK_PAGE
from sqlalchemy import select
from test_comments_inbox import add_post, stored
from test_mcp import call, grant, mcp_client, payload  # noqa: F401  (mcp_client is a fixture)
from test_mcp_articles import allow_publish
from test_telegram import TOKEN as BOT_TOKEN
from worker_helpers import add_user, committed  # noqa: F401  (fixtures)

from reels_api import comment_replies, comments_inbox, telegram
from reels_api.models import (
    AffiliateProduct,
    CommentReplyLog,
    Fanpage,
    PageComment,
    Publication,
    TelegramNotice,
    Video,
)
from reels_api.sessions import now
from reels_api.storage import DirectoryStorage

ANSWER = "Dạ nấu khoảng 20 phút là mềm ạ."


@pytest.fixture
def me(db):
    return make_user(db)


@pytest.fixture
def no_gap(monkeypatch):
    """The setting of the seconds between two replies on a Page, for tests that send several."""
    monkeypatch.setenv("COMMENT_REPLY_GAP_SECONDS", "0")


def asked(db, storage, user, fakes, text: str = "Món này nấu bao lâu?") -> tuple[Publication, PageComment]:
    """A visitor's comment under a live reel of the member's Page, read by the worker."""
    post = add_post(db, storage, user, fakes)
    remote_id = fakes.add_visitor_comment(post.remote_id, text, "Chị Lan")
    comments_inbox.read(db, post)
    return post, db.scalar(select(PageComment).where(PageComment.remote_id == remote_id))


def reply(db, user, comment_id: int, message: str = ANSWER, force: bool = False) -> dict:
    return comment_replies.reply(db, user.id, "Claude", comment_id, message, force)


def page_replies(fakes, comment: PageComment) -> list[str]:
    return [one["message"] for one in fakes.facebook_comments.values() if one["object"] == comment.remote_id]


def codes(db) -> list[str]:
    db.expire_all()
    return [row.code for row in db.scalars(select(CommentReplyLog).order_by(CommentReplyLog.id))]


def test_a_reply_goes_up_as_the_page_and_is_kept(db, me, storage, fakes):
    _, comment = asked(db, storage, me, fakes)

    answer = reply(db, me, comment.id, f"  {ANSWER}  ")

    (sent_id,) = [key for key, one in fakes.facebook_comments.items() if one["object"] == comment.remote_id]
    assert answer == {
        "ok": True,
        "comment_id": comment.id,
        "reply_fb_id": sent_id,
        "reply_url": f"https://www.facebook.com/{sent_id}",
        "replied_at": answer["replied_at"],
        "fanpage": "Trang Dưỡng Sinh",
    }
    assert page_replies(fakes, comment) == [ANSWER]
    assert fakes.facebook_comments[sent_id]["from"]["id"] == FACEBOOK_PAGE
    (row,) = stored(db)
    assert (row.reply_id, row.reply_text, row.replied_by, row.handled_by_id, row.answered, row.error) == (
        sent_id,
        ANSWER,
        "Claude (MCP)",
        me.id,
        True,
        None,
    )
    assert row.reply_sent_at is not None
    (entry,) = db.scalars(select(CommentReplyLog))
    assert (entry.comment_id, entry.user_id, entry.app, entry.code, entry.attempted) == (
        comment.id,
        me.id,
        "Claude",
        "ok",
        True,
    )


def test_the_next_reading_keeps_the_reply_and_adds_no_comment_of_the_page(db, me, storage, fakes):
    post, comment = asked(db, storage, me, fakes)
    reply(db, me, comment.id)

    comments_inbox.read(db, post)

    (row,) = stored(db)
    assert (row.id, row.reply_text, row.replied_by, row.answered) == (comment.id, ANSWER, "Claude (MCP)", True)
    assert row.reply_sent_at is not None


def test_a_comment_is_replied_to_once_unless_forced(db, me, storage, fakes, no_gap):
    _, comment = asked(db, storage, me, fakes)
    reply(db, me, comment.id)

    again = reply(db, me, comment.id, "Gửi nữa")

    assert (again["ok"], again["error"], again["reply"]["message"]) == (False, "already_replied", ANSWER)
    assert page_replies(fakes, comment) == [ANSWER]
    assert reply(db, me, comment.id, "Gửi nữa", force=True)["ok"] is True
    assert page_replies(fakes, comment) == [ANSWER, "Gửi nữa"]
    assert stored(db)[0].reply_text == "Gửi nữa"


def test_a_comment_answered_on_facebook_needs_force(db, me, storage, fakes):
    _, comment = asked(db, storage, me, fakes)
    comment.answered = True
    db.commit()

    refused = reply(db, me, comment.id)

    assert (refused["error"], refused["reply"]) == ("already_replied", None)
    assert fakes.facebook_comment_calls == 0


def test_only_the_pages_owner_replies(db, me, storage, fakes):
    _, comment = asked(db, storage, me, fakes)
    teammate = make_user(db, email="binh@doi.vn", name="Trần Bình")

    assert reply(db, teammate, comment.id)["error"] == "not_found"
    assert reply(db, me, 999999)["error"] == "not_found"
    assert fakes.facebook_comment_calls == 0
    assert codes(db) == ["not_found", "not_found"]


@pytest.mark.parametrize("message", ["   ", "a" * 8001])
def test_an_empty_or_too_long_reply_is_refused(db, me, storage, fakes, message):
    _, comment = asked(db, storage, me, fakes)

    assert reply(db, me, comment.id, message)["error"] == "invalid_message"
    assert fakes.facebook_comment_calls == 0


def test_a_stopped_page_is_refused(db, me, storage, fakes):
    post, comment = asked(db, storage, me, fakes)
    db.get(Fanpage, post.fanpage_id).active = False
    db.commit()

    assert reply(db, me, comment.id)["error"] == "page_inactive"
    assert fakes.facebook_comment_calls == 0


def test_a_banned_word_of_the_group_is_named(db, me, storage, fakes):
    post, comment = asked(db, storage, me, fakes)
    topic = first_topic(db)
    topic.banned_words = ["chữa khỏi"]
    db.get(Video, post.video_id).knowledge_topic_id = topic.id
    db.commit()

    refused = reply(db, me, comment.id, "Món này Chữa Khỏi đau lưng ạ")

    assert (refused["error"], refused["words"]) == ("banned_word", ["chữa khỏi"])
    assert fakes.facebook_comment_calls == 0


def test_a_teammates_product_link_is_refused(db, me, storage, fakes):
    _, comment = asked(db, storage, me, fakes)
    teammate = make_user(db, email="binh@doi.vn", name="Trần Bình")
    db.add(
        AffiliateProduct(
            knowledge_topic_id=first_topic(db).id,
            name="Nồi hầm",
            url="https://s.shopee.vn/noiham",
            shop_name="Shop",
            shop_type="mall",
            rating=5,
            sold=100,
            price=100000,
            commission_rate=10,
            created_by_id=teammate.id,
        )
    )
    db.commit()

    refused = reply(db, me, comment.id, "Mua ở đây ạ: s.shopee.vn/noiham.")

    assert refused["error"] == "product_owner_mismatch" and "Trần Bình" in refused["message"]
    assert fakes.facebook_comment_calls == 0


@pytest.mark.parametrize(
    ("status", "facebook_code", "error"),
    [
        (400, 190, "token_invalid"),
        (403, 10, "permission_denied"),
        (403, 200, "permission_denied"),
        (400, 368, "rate_limited_by_facebook"),
        (400, 4, "rate_limited"),
        (400, 17, "rate_limited"),
        (400, 32, "rate_limited"),
        (400, 613, "rate_limited"),
        (400, 1705, "facebook_error"),
    ],
)
def test_facebooks_refusals_are_named_and_kept(db, me, storage, fakes, status, facebook_code, error):
    _, comment = asked(db, storage, me, fakes)
    fakes.facebook_comment_error = (status, facebook_code, "Facebook says no")

    refused = reply(db, me, comment.id)

    assert (refused["ok"], refused["error"], refused["facebook_code"]) == (False, error, facebook_code)
    assert refused["facebook_message"] == "Facebook says no"
    assert ("retry_at" in refused) == (error.startswith("rate_limited"))
    if error == "facebook_error":
        assert refused["message"] == "Facebook says no"
    (row,) = stored(db)
    assert (row.reply_id, row.answered, row.dismissed_at) == (None, False, None)
    assert row.error == refused["message"]
    assert codes(db) == [error]


def test_a_comment_facebook_no_longer_has_is_closed(db, me, storage, fakes):
    _, comment = asked(db, storage, me, fakes)
    del fakes.facebook_comments[comment.remote_id]

    assert reply(db, me, comment.id)["error"] == "comment_not_found"

    (row,) = stored(db)
    assert row.dismissed_at is not None
    assert comments_inbox.state(row) == "dismissed"


def test_a_comment_is_not_closed_while_the_token_cannot_read_the_post(db, me, storage, fakes):
    post, comment = asked(db, storage, me, fakes)
    del fakes.facebook_comments[comment.remote_id]
    fakes.reels[post.remote_id]["lost"] = True

    assert reply(db, me, comment.id)["error"] == "comment_not_found"
    assert stored(db)[0].dismissed_at is None


def test_facebooks_spam_block_stops_the_page_for_a_day_and_tells_its_owner(db, me, storage, fakes, monkeypatch):
    monkeypatch.setenv("COMMENT_REPLY_GAP_SECONDS", "0")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    me.telegram_chat_id, me.telegram_linked_at = 42, now() - timedelta(minutes=1)
    db.commit()
    _, comment = asked(db, storage, me, fakes)
    fakes.facebook_comment_error = (400, 368, "Blocked")
    reply(db, me, comment.id)
    fakes.facebook_comment_error = None

    refused = reply(db, me, comment.id)

    assert refused["error"] == "rate_limited_by_facebook" and refused["retry_at"]
    assert fakes.facebook_comment_calls == 1
    telegram.collect(db)
    telegram.collect(db)
    notices = [row for row in db.scalars(select(TelegramNotice)) if row.key.startswith("reply_block:")]
    assert len(notices) == 1 and "Trang Dưỡng Sinh" in notices[0].text
    for row in db.scalars(select(CommentReplyLog)):
        row.created_at -= timedelta(hours=25)
    db.commit()
    assert reply(db, me, comment.id)["ok"] is True


def test_two_replies_on_a_page_are_ten_seconds_apart(db, me, storage, fakes):
    _, first = asked(db, storage, me, fakes)
    _, second = asked(db, storage, me, fakes)
    reply(db, me, first.id)

    refused = reply(db, me, second.id)

    assert refused["error"] == "rate_limited" and refused["retry_at"]
    assert fakes.facebook_comment_calls == 1


def test_a_page_has_a_cap_of_replies_an_hour(db, me, storage, fakes, no_gap, monkeypatch):
    monkeypatch.setenv("COMMENT_REPLIES_PER_HOUR", "2")
    comments = [asked(db, storage, me, fakes)[1] for _ in range(3)]
    assert [reply(db, me, one.id)["ok"] for one in comments[:2]] == [True, True]

    assert reply(db, me, comments[2].id)["error"] == "rate_limited"
    assert fakes.facebook_comment_calls == 2


def test_the_same_link_goes_five_times_an_hour(db, me, storage, fakes, no_gap):
    comments = [asked(db, storage, me, fakes)[1] for _ in range(6)]
    typed = ["https://s.shopee.vn/abc", "s.shopee.vn/abc", "http://s.shopee.vn/abc.", "(s.shopee.vn/abc)"]
    for comment, link in zip(comments[:5], [*typed, "https://s.shopee.vn/abc"], strict=True):
        assert reply(db, me, comment.id, f"Link đây ạ {link}")["ok"] is True, link

    assert reply(db, me, comments[5].id, "Link: https://s.shopee.vn/abc")["error"] == "link_repeat_limited"
    assert reply(db, me, comments[5].id, "Link khác: https://s.shopee.vn/abcd")["ok"] is True


def test_a_lost_answer_is_looked_for_before_sending_again(db, me, storage, fakes, no_gap):
    _, comment = asked(db, storage, me, fakes)
    fakes.facebook_comment_replies_lost = 1

    assert reply(db, me, comment.id)["error"] == "reply_unconfirmed"
    assert reply(db, me, comment.id)["ok"] is True

    assert page_replies(fakes, comment) == [ANSWER]
    assert fakes.facebook_comment_calls == 1
    assert stored(db)[0].reply_text == ANSWER


def test_a_lost_answer_the_worker_already_saw_is_still_recorded(db, me, storage, fakes, no_gap):
    post, comment = asked(db, storage, me, fakes)
    fakes.facebook_comment_replies_lost = 1
    reply(db, me, comment.id)
    comments_inbox.read(db, post)

    other = reply(db, me, comment.id, "Nội dung khác")

    assert (other["error"], other["reply"]["message"]) == ("already_replied", ANSWER)
    assert page_replies(fakes, comment) == [ANSWER]
    assert stored(db)[0].reply_text == ANSWER


def test_two_calls_at_once_send_one_reply(committed, fakes, tmp_path):  # noqa: F811
    user = add_user(committed)
    with committed() as db:
        _, comment = asked(db, DirectoryStorage(tmp_path / "storage"), user, fakes)
    start, answers = threading.Barrier(2), []

    def send() -> None:
        with committed() as db:
            start.wait()
            answers.append(reply(db, user, comment.id))

    threads = [threading.Thread(target=send) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(answer["ok"] for answer in answers) == [False, True]
    assert {answer.get("error") for answer in answers} <= {None, "in_progress", "already_replied"}
    assert page_replies(fakes, comment) == [ANSWER]
    with committed() as db:
        db.execute(PageComment.__table__.delete())
        db.commit()


def test_the_assistant_replies_and_the_comment_leaves_the_open_list(mcp_client, db, storage, fakes):  # noqa: F811
    me, _, tokens, _ = grant(mcp_client, db)
    allow_publish(db)
    token = tokens["access_token"]
    _, comment = asked(db, storage, me, fakes)

    answer = payload(call(mcp_client, token, "reply_comment", comment_id=comment.id, message=ANSWER))

    assert answer["ok"] is True, answer
    assert payload(call(mcp_client, token, "list_comments"))["comments"] == []
    (row,) = payload(call(mcp_client, token, "list_comments", state="all"))["comments"]
    assert (row["reply"]["message"], row["reply"]["replied_at"]) == (ANSWER, answer["replied_at"])
    assert row["reply"]["replied_by"].endswith("(MCP)")


def test_replying_needs_the_posting_right(mcp_client, db, storage, fakes):  # noqa: F811
    me, _, tokens, _ = grant(mcp_client, db)
    _, comment = asked(db, storage, me, fakes)

    refused = call(mcp_client, tokens["access_token"], "reply_comment", comment_id=comment.id, message=ANSWER)

    assert refused["isError"] and "quyền đăng bài" in refused["content"][0]["text"]
    assert fakes.facebook_comment_calls == 0


def test_a_reply_finishing_while_a_second_call_checks_is_seen(committed, fakes, tmp_path, monkeypatch):  # noqa: F811
    user = add_user(committed)
    with committed() as db:
        post, comment = asked(db, DirectoryStorage(tmp_path / "storage"), user, fakes)
        first = CommentReplyLog(
            comment_id=comment.id,
            fanpage_id=post.fanpage_id,
            user_id=user.id,
            app="Claude",
            message=ANSWER,
            code="sending",
            attempted=True,
            created_at=now(),
        )
        db.add(first)
        db.commit()
        first_id, comment_id = first.id, comment.id

    def finish() -> None:
        """The first call's answer arrives."""
        with committed() as other:
            other.get(CommentReplyLog, first_id).code = "ok"
            row = other.get(PageComment, comment_id)
            row.reply_id, row.reply_text, row.reply_sent_at, row.answered = "1_2", ANSWER, now(), True
            other.commit()

    with committed() as db:
        refresh = db.refresh

        def refresh_then_finish(instance, *args, **kwargs) -> None:
            refresh(instance, *args, **kwargs)
            if isinstance(instance, PageComment):
                finish()

        monkeypatch.setattr(db, "refresh", refresh_then_finish)
        answer = reply(db, user, comment_id)

    assert answer["error"] in ("in_progress", "already_replied")
    assert page_replies(fakes, comment) == []
