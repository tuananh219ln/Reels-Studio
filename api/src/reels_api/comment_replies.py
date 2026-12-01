"""A public reply, as the Page, to a visitor's comment under a post the app made: MCP "Trả lời bình luận Facebook"
(docs/decisions/2026-12-01-comment-reply-mcp.md). The member approves the words in their assistant's chat; the app
sends them in the request, so the assistant gets Facebook's answer at once.

Every call is written to `comment_reply_log`, refused ones too, never with a token. The log is also what the limits are
counted from: replies an hour and seconds between two on a Page, the same link repeated, and the day's pause after
Facebook calls a Page's replies spam (#368).

Never sent twice: the attempt is claimed (logged "sending", committed) under the Page's row lock before Facebook is
asked, so a parallel call sees it. An attempt whose answer was lost is looked for on Facebook before anything is sent
for that comment again, as the affiliate comment is (post_comments.py).
"""

import logging
import re
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import joinedload

from . import affiliate, articles, comments_inbox, config, facebook, fanpages, knowledge
from .facebook import FacebookError
from .models import AffiliateProduct, Article, CommentReplyLog, Fanpage, PageComment, Publication, Video
from .script_rules import banned_hits
from .sessions import now

log = logging.getLogger("reels_api.comment_replies")

MAX_LENGTH = 8000
OK, SENDING, UNCONFIRMED = "ok", "sending", "reply_unconfirmed"
# The codes of a call whose reply is, or may be, on Facebook: what the hourly limits count.
MAY_BE_UP = (OK, SENDING, UNCONFIRMED)
SPAM_BLOCK = 368  # Facebook's "blocked for a while, this looks like spam"
BLOCKED_FOR = timedelta(hours=24)
# Longer than a request to Facebook may take: past it, a "sending" call is one whose answer will never come.
CLAIM_TTL = timedelta(minutes=2)
# Facebook does not say when its call limit opens again.
RETRY_AFTER = timedelta(hours=1)

# Every link in a reply: any "http(s)://" or "www." address, and a Shopee one typed without them ("s.shopee.vn/abc").
LINK = re.compile(
    r"(?:https?://|www\.)[^\s<>\"']+|(?<![\w.@/-])(?:(?:s|m)\.)?(?:shopee\.vn|shp\.ee|shope\.ee)/[^\s<>\"']+", re.I
)


class Refused(Exception):
    """Why no reply was made: a stable `code`, a Vietnamese message and what else the assistant should know."""

    def __init__(self, code: str, message: str, **extra):
        super().__init__(message)
        self.code, self.message, self.extra = code, message, extra


def link_key(url: str) -> str:
    """One way to write a link, so the same one is counted once however it is typed."""
    bare = re.sub(r"^(?:https?://)?(?:www\.)?", "", url.strip(), flags=re.I).rstrip(".,;:!?)]}…")
    host, slash, rest = bare.partition("/")
    return host.lower() + slash + rest


def links(text: str) -> set[str]:
    return {link_key(found) for found in LINK.findall(text)}


def reply(db: DbSession, user_id: int, app: str, comment_id: int, message: str, force: bool = False) -> dict:
    """Reply to the comment for the member; answers {"ok": True, ...} or {"ok": False, "error", "message", ...}.
    Commits."""
    text = message.strip()
    call = CommentReplyLog(
        comment_id=comment_id, user_id=user_id, app=app[:80], message=text[:MAX_LENGTH], created_at=now()
    )
    try:
        comment, page_row, page, unsettled = _claim(db, call, text, force)
        return _send(db, call, comment, page_row, page, unsettled, text, force)
    except Refused as refusal:
        call.code = refusal.code
        db.add(call)
        db.commit()
        _journal(call)
        return {"ok": False, "error": refusal.code, "message": refusal.message, **refusal.extra}


def _journal(call: CommentReplyLog) -> None:
    log.info(
        "Comment reply: fanpage %s, comment %s, member %s, app %s: %s",
        call.fanpage_id,
        call.comment_id,
        call.user_id,
        call.app or "-",
        call.code,
    )


def _claim(db: DbSession, call: CommentReplyLog, text: str, force: bool):
    """Every check before Facebook is asked; passed, the call is committed as "sending"."""
    comment = db.get(PageComment, call.comment_id)
    post = db.get(Publication, comment.publication_id) if comment else None
    page_row = db.get(Fanpage, post.fanpage_id) if post and post.fanpage_id else None
    if page_row is None or page_row.owner_id != call.user_id:
        raise Refused("not_found", "Không tìm thấy bình luận này trên Page của bạn")
    call.fanpage_id = page_row.id
    if not text or len(text) > MAX_LENGTH:
        raise Refused("invalid_message", f"Câu trả lời phải có từ 1 đến {MAX_LENGTH} ký tự")
    # One claim at a time per Page: two calls cannot both pass the checks below.
    db.execute(select(Fanpage.id).where(Fanpage.id == page_row.id).with_for_update(key_share=True))
    last = db.scalar(
        select(CommentReplyLog)
        .where(
            CommentReplyLog.comment_id == comment.id,
            CommentReplyLog.attempted.is_(True),
            CommentReplyLog.code.in_(MAY_BE_UP),
        )
        .order_by(CommentReplyLog.id.desc())
        .limit(1)
    )
    # Read after the log, never before: an earlier call writes both in one commit, so one that finishes between the two
    # reads is seen either as still sending or as the comment's reply.
    db.refresh(comment)
    db.refresh(page_row)
    if last is not None and last.code == SENDING and last.created_at > call.created_at - CLAIM_TTL:
        raise Refused("in_progress", "Bình luận này đang được trả lời, đọc lại sau ít phút")
    unsettled = last if last is not None and last.code != OK else None
    if not force:
        if comment.reply_id is not None:
            raise Refused("already_replied", "Bình luận này đã được trả lời", reply=comments_inbox.reply_of(comment))
        # An answer found on Facebook may be the very reply whose answer was lost: that one is looked for below.
        if comment.answered and unsettled is None:
            raise Refused("already_replied", "Page đã trả lời bình luận này trên Facebook", reply=None)
    if not page_row.active:
        raise Refused("page_inactive", f"Fanpage “{page_row.name}” đang ngừng dùng, hãy dùng lại trong Kết nối Fanpage")
    try:
        page = fanpages.load_page(db, page_row.id)
    except FacebookError as err:
        raise Refused("page_inactive", err.message) from None
    _check_words(db, post, text)
    _check_products(db, page_row, text)
    _check_limits(db, page_row, text, call.created_at)

    call.attempted, call.code = True, SENDING
    db.add(call)
    db.commit()
    return comment, page_row, page, unsettled


def _check_words(db: DbSession, post: Publication, text: str) -> None:
    if post.article_id is not None:
        group = articles.group_of(db, db.get(Article, post.article_id))
        words = group.banned_words if group else []
    else:
        words = knowledge.banned_words(db, db.get(Video, post.video_id))
    if hits := banned_hits(text, words):
        raise Refused("banned_word", "Câu trả lời có từ cấm của nhóm chủ đề: " + ", ".join(hits), words=hits)


def _check_products(db: DbSession, page: Fanpage, text: str) -> None:
    """A Page only carries the products of its owner's stock (decision 2026-11-30): a saved link of a teammate's
    product is refused, unless the owner saved the same link."""
    written = links(text)
    if not written:
        return
    bare = func.regexp_replace(AffiliateProduct.url, r"^https?://(www\.)?", "")
    found = db.scalars(
        select(AffiliateProduct)
        .options(joinedload(AffiliateProduct.created_by))
        .where(AffiliateProduct.platform == "shopee", AffiliateProduct.url != "", func.strpos(text, bare) > 0)
    ).all()
    named = [one for one in found if link_key(one.url) in written]
    own = {link_key(one.url) for one in named if affiliate.of_owner(one, page)}
    wrong = [one for one in named if link_key(one.url) not in own]
    if wrong:
        names = ", ".join(f"“{one.name}” (của {one.created_by.name})" for one in wrong)
        raise Refused(
            "product_owner_mismatch",
            f"Page “{page.name}” chỉ nhận link sản phẩm trong kho của chủ Page. Hãy đổi link: {names}",
        )


def _check_limits(db: DbSession, page: Fanpage, text: str, at: datetime) -> None:
    of_page = CommentReplyLog.fanpage_id == page.id
    blocked = db.scalar(
        select(func.max(CommentReplyLog.created_at)).where(
            of_page, CommentReplyLog.facebook_code == SPAM_BLOCK, CommentReplyLog.created_at > at - BLOCKED_FOR
        )
    )
    if blocked is not None:
        raise Refused(
            "rate_limited_by_facebook",
            f"Facebook đã chặn trả lời trên Page “{page.name}” vì nghi spam, app dừng gửi trong 24 giờ",
            retry_at=(blocked + BLOCKED_FOR).isoformat(),
        )
    gap = timedelta(seconds=config.comment_reply_gap_seconds())
    latest = db.scalar(select(func.max(CommentReplyLog.created_at)).where(of_page, CommentReplyLog.attempted.is_(True)))
    if latest is not None and at - latest < gap:
        raise Refused(
            "rate_limited",
            f"Hai câu trả lời trên cùng một Page cách nhau ít nhất {gap.seconds} giây",
            retry_at=(latest + gap).isoformat(),
        )
    hour = timedelta(hours=1)
    recent = db.execute(
        select(CommentReplyLog.created_at, CommentReplyLog.message)
        .where(
            of_page,
            CommentReplyLog.attempted.is_(True),
            CommentReplyLog.code.in_(MAY_BE_UP),
            CommentReplyLog.created_at > at - hour,
        )
        .order_by(CommentReplyLog.created_at)
    ).all()
    cap = config.comment_replies_per_hour()
    if len(recent) >= cap:
        raise Refused(
            "rate_limited",
            f"Page “{page.name}” đã đủ {cap} câu trả lời trong một giờ",
            retry_at=(recent[len(recent) - cap].created_at + hour).isoformat(),
        )
    repeats = config.comment_reply_link_repeats()
    for link in sorted(links(text)):
        used = [row.created_at for row in recent if link in links(row.message)]
        if len(used) >= repeats:
            raise Refused(
                "link_repeat_limited",
                f"Link {link} đã dùng {repeats} lần trong một giờ trên Page “{page.name}”",
                retry_at=(used[len(used) - repeats] + hour).isoformat(),
            )


def _send(
    db: DbSession,
    call: CommentReplyLog,
    comment: PageComment,
    page_row: Fanpage,
    page: facebook.Page,
    unsettled: CommentReplyLog | None,
    text: str,
    force: bool,
) -> dict:
    if unsettled is not None:
        try:
            found = facebook.page_comment(page, comment.remote_id, unsettled.message)
        except FacebookError as err:
            return _failed(db, call, comment, page, err, sending=False)
        if found:
            unsettled.code = OK
            _record(comment, call, found, unsettled.message)
            if unsettled.message == text:
                return _done(db, call, comment, page_row)
            if not force:
                db.flush()
                raise Refused(
                    "already_replied",
                    "Lần gửi trước đã lên Facebook với nội dung khác",
                    reply=comments_inbox.reply_of(comment),
                )
    try:
        reply_id = facebook.post_comment(page, comment.remote_id, text)
    except FacebookError as err:
        return _failed(db, call, comment, page, err, sending=True)
    if not reply_id:
        return _failed(db, call, comment, page, FacebookError("Facebook không trả id câu trả lời"), sending=True)
    _record(comment, call, reply_id, text)
    return _done(db, call, comment, page_row)


def _record(comment: PageComment, call: CommentReplyLog, reply_id: str, message: str) -> None:
    comment.reply_id, comment.reply_text, comment.reply_sent_at = reply_id, message, now()
    comment.replied_by = f"{call.app or 'Trợ lý AI'} (MCP)"
    comment.handled_by_id = call.user_id
    comment.answered, comment.error, comment.dismissed_at = True, None, None


def _done(db: DbSession, call: CommentReplyLog, comment: PageComment, page: Fanpage) -> dict:
    call.code = OK
    db.commit()
    _journal(call)
    return {
        "ok": True,
        "comment_id": comment.id,
        "reply_fb_id": comment.reply_id,
        "reply_url": f"https://www.facebook.com/{comment.reply_id}",
        "replied_at": comment.reply_sent_at.isoformat(),
        "fanpage": page.name,
    }


def _failed(
    db: DbSession,
    call: CommentReplyLog,
    comment: PageComment,
    page: facebook.Page,
    err: FacebookError,
    sending: bool,
) -> dict:
    """Facebook refused, or did not answer. `sending`: the reply itself was on its way, so with no clear refusal it
    may be up."""
    at, extra = now(), {}
    if err.code in facebook.TOKEN_ERRORS:
        code = "token_invalid"
        message = "Token Facebook hết hạn hoặc bị thu hồi: hãy kết nối lại fanpage trong Kết nối Fanpage"
    elif err.code in facebook.PERMISSION_ERRORS:
        code = "permission_denied"
        message = "Token Facebook chưa có quyền bình luận (pages_manage_engagement): hãy dán token mới"
    elif err.code == 100:
        code = "comment_not_found"
        # Facebook says 100 too for what a token may not read (2026-11-13): close the comment only while the same
        # token still reads the post it is under.
        post = db.get(Publication, comment.publication_id)
        if facebook.can_read(page, post.remote_id):
            comment.dismissed_at = at
            message = "Bình luận không còn trên Facebook, app đã đánh dấu là đã đóng"
        else:
            message = "Facebook không tìm thấy bình luận, và token cũng không đọc được bài: hãy xem bài và token"
    elif err.code == SPAM_BLOCK:
        code = "rate_limited_by_facebook"
        message = "Facebook chặn tạm vì nghi spam: app dừng trả lời trên Page này trong 24 giờ"
        extra["retry_at"] = (call.created_at + BLOCKED_FOR).isoformat()
    elif err.code in facebook.RATE_LIMIT_ERRORS or err.status == 429:
        code = "rate_limited"
        message = "Facebook đang giới hạn lượt gọi, thử lại sau"
        extra["retry_at"] = (at + RETRY_AFTER).isoformat()
    elif sending and (err.status == 0 or err.status >= 500):
        code = UNCONFIRMED
        message = (
            "Không rõ Facebook đã nhận câu trả lời chưa. Gọi lại với cùng nội dung: app tìm trên Facebook trước, "
            "chưa có mới gửi"
        )
    else:
        code = "facebook_error"
        message = err.reason or err.message
    if err.code is not None:
        extra |= {"facebook_code": err.code, "facebook_message": err.reason}
    call.code, call.facebook_code = code, err.code
    comment.error = message
    db.commit()
    _journal(call)
    log.warning("Could not reply to comment %s: %s %s", comment.id, err.message, err.detail)
    return {"ok": False, "error": code, "message": message, **extra}
