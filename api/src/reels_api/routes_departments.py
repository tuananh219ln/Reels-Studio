"""Departments: the director makes one, adds members and gives each of them Pages; /muse reads it
(docs/decisions/2026-12-02-departments.md)."""

import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import joinedload

from . import avatars, departments, muse_tasks, remote_media
from .db import get_db
from .errors import ApiError
from .mcp_auth import app_of, clean_label, registered
from .models import Department, Fanpage, McpConnection, Publication, Session, User, Video
from .routes_auth import rule_error
from .routes_users import NewUserBody, add_user
from .rules import RuleError, avatar_initial, clean_name
from .sessions import current_member
from .storage import DirectoryStorage, get_storage

router = APIRouter(prefix="/api/departments")


class NameBody(BaseModel):
    name: str


class MemberBody(BaseModel):
    user_id: int | None = None
    email: str | None = None
    name: str | None = None
    password: str | None = None


class PageBody(BaseModel):
    fanpage_id: int


def current_director(me: Session = Depends(current_member)) -> Session:
    if not me.user.is_director:
        raise ApiError(403, "director_only", "Chỉ giám đốc mới làm được việc này")
    return me


def _clean_department_name(name: str) -> str:
    try:
        return clean_name(name)
    except RuleError as err:
        raise rule_error(err) from None


def _department(db: DbSession, department_id: int) -> Department:
    row = db.get(Department, department_id)
    if row is None:
        raise ApiError(404, "department_not_found", "Không tìm thấy phòng")
    return row


def _member(db: DbSession, department: Department, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None or user.department_id != department.id:
        raise ApiError(404, "member_not_found", "Người này không thuộc phòng")
    return user


def _page_payload(page: Fanpage) -> dict:
    return {
        "id": page.id,
        "name": page.name,
        "picture_url": page.picture_url,
        "active": page.active,
        "token": departments.token_state(page),
        "token_error": page.check_error,
        "checked_at": page.checked_at.isoformat() if page.checked_at else None,
        "followers": page.followers_count,
    }


def _connection_payload(row: McpConnection) -> dict:
    return {
        "id": row.id,
        "app": app_of(registered(row.client.redirect_uri)[0]),
        "label": row.label,
        "expires_at": row.expires_at.isoformat(),
        "last_used_at": row.last_used_at.isoformat() if row.last_used_at else None,
    }


SEATS_MAX = 20
WEEK = timedelta(days=7)


def _is_muse(row: McpConnection) -> bool:
    return app_of(registered(row.client.redirect_uri)[0]) == "Muse"


def _director_part(db: DbSession, department: Department, viewer: User, members: list[dict]) -> dict:
    """The director's own box on the chart, the numbers over the whole department and the director's Pages not yet
    given (docs/decisions/2026-12-02-muse-org-chart.md). Only the director sees more than the name."""
    director = viewer if viewer.is_director else db.get(User, department.created_by_id or 0)
    if director is None:
        return {"director": None}
    named = {
        "id": director.id,
        "name": director.name,
        "email": director.email,
        "initial": avatar_initial(director.name),
        "avatar_url": avatars.url(director),
        "assistant_avatar_url": avatars.url(director, assistant=True),
    }
    if not viewer.is_director:
        return {"director": named}
    now = datetime.now(UTC)
    mine = db.scalars(
        select(Fanpage).where(Fanpage.owner_id == viewer.id, Fanpage.active.is_(True)).order_by(Fanpage.id)
    ).all()
    connections = [
        row
        for row in db.scalars(
            select(McpConnection)
            .join(Session, Session.id == McpConnection.session_id)
            .where(Session.user_id == viewer.id)
            .order_by(McpConnection.last_used_at.desc().nulls_last(), McpConnection.id.desc())
        )
        if _is_muse(row)
    ]
    given = sum(len(member["pages"]) for member in members)
    connected = sum(
        1
        for member in members
        if any(
            row["app"] == "Muse" and datetime.fromisoformat(row["expires_at"]) > now for row in member["connections"]
        )
    )
    ids = [viewer.id] + [member["id"] for member in members]
    posted = (
        db.scalar(
            select(func.count())
            .select_from(Publication)
            .where(
                Publication.created_by_id.in_(ids),
                Publication.video_id.is_not(None),
                Publication.status == "published",
                Publication.published_at >= now - WEEK,
            )
        )
        or 0
    )
    return {
        "director": {
            **named,
            "pages": len(mine),
            "connections": [_connection_payload(row) for row in connections],
        },
        "director_pages": [_page_payload(page) for page in mine],
        "totals": {
            "members": len(members),
            "connected": connected,
            "pages_given": given,
            "pages_all": given + len(mine),
            "published_7d": posted,
        },
    }


def _overview(db: DbSession, department: Department, viewer: User, only: int | None = None) -> dict:
    members = db.scalars(
        select(User).where(User.department_id == department.id).order_by(User.created_at, User.id)
    ).all()
    if only is not None:
        members = [member for member in members if member.id == only]
    ids = [member.id for member in members]
    pages: dict[int, list[Fanpage]] = {}
    for page in db.scalars(select(Fanpage).where(Fanpage.owner_id.in_(ids)).order_by(Fanpage.id)):
        pages.setdefault(page.owner_id, []).append(page)
    connections: dict[int, list[McpConnection]] = {}
    for connection, owner_id in db.execute(
        select(McpConnection, Session.user_id)
        .join(Session, Session.id == McpConnection.session_id)
        .where(Session.user_id.in_(ids))
        .order_by(McpConnection.id)
    ):
        connections.setdefault(owner_id, []).append(connection)
    task_counts = muse_tasks.counts(db, ids)
    muse_use = departments.muse_use(db, ids)
    made = dict(
        db.execute(
            select(Video.created_by_id, func.count()).where(Video.created_by_id.in_(ids)).group_by(Video.created_by_id)
        ).all()
    )
    rendered = dict(
        db.execute(
            select(Video.created_by_id, func.count())
            .where(Video.created_by_id.in_(ids), Video.mp4_key.is_not(None))
            .group_by(Video.created_by_id)
        ).all()
    )
    posts: dict[tuple[int, str], int] = {
        (user_id, status): count
        for user_id, status, count in db.execute(
            select(Publication.created_by_id, Publication.status, func.count())
            .where(
                Publication.created_by_id.in_(ids),
                Publication.video_id.is_not(None),
                Publication.status.in_(("scheduled", "published")),
            )
            .group_by(Publication.created_by_id, Publication.status)
        ).all()
    }
    cards = [
        {
            "id": member.id,
            "name": member.name,
            "email": member.email,
            "initial": avatar_initial(member.name),
            "avatar_url": avatars.url(member),
            "is_active": member.is_active,
            "pages": [_page_payload(page) for page in pages.get(member.id, [])],
            "muse_use": muse_use[member.id],
            "tasks": {status: task_counts.get(member.id, {}).get(status, 0) for status in ("pending", "doing", "done")},
            "connections": [_connection_payload(row) for row in connections.get(member.id, [])],
            "videos": {
                "made": made.get(member.id, 0),
                "rendered": rendered.get(member.id, 0),
                "scheduled": posts.get((member.id, "scheduled"), 0),
                "published": posts.get((member.id, "published"), 0),
            },
        }
        for member in members
    ]
    return {
        "id": department.id,
        "name": department.name,
        "page_limit": departments.PAGE_LIMIT,
        "seats": department.seats,
        "members": cards,
        **_director_part(db, department, viewer, cards),
    }


@router.get("")
def list_departments(me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    """The director reads every department; a member reads only their own, with only their own card."""
    if me.user.is_director:
        rows = db.scalars(select(Department).order_by(Department.id)).all()
        return {"is_director": True, "departments": [_overview(db, row, me.user) for row in rows]}
    if me.user.department_id is None:
        return {"is_director": False, "departments": []}
    row = _department(db, me.user.department_id)
    return {"is_director": False, "departments": [_overview(db, row, me.user, only=me.user_id)]}


def _headcount(db: DbSession, department: Department) -> int:
    return db.scalar(select(func.count()).select_from(User).where(User.department_id == department.id)) or 0


class SeatsBody(BaseModel):
    seats: int


@router.put("/{department_id}/seats")
def set_seats(
    department_id: int, body: SeatsBody, me: Session = Depends(current_director), db: DbSession = Depends(get_db)
) -> dict:
    """The director sets how many chairs the chart draws: at least the people sitting, at most SEATS_MAX."""
    row = _department(db, department_id)
    seated = _headcount(db, row)
    if not max(seated, 1) <= body.seats <= SEATS_MAX:
        raise ApiError(
            422, "invalid_value", f"Số ghế phải từ {max(seated, 1)} (số người đang trong phòng) đến {SEATS_MAX}"
        )
    row.seats = body.seats
    db.commit()
    return _overview(db, row, me.user)


@router.post("", status_code=201)
def create_department(body: NameBody, me: Session = Depends(current_director), db: DbSession = Depends(get_db)) -> dict:
    row = Department(name=_clean_department_name(body.name), created_by_id=me.user_id)
    db.add(row)
    db.commit()
    return _overview(db, row, me.user)


@router.patch("/{department_id}")
def rename_department(
    department_id: int, body: NameBody, me: Session = Depends(current_director), db: DbSession = Depends(get_db)
) -> dict:
    row = _department(db, department_id)
    row.name = _clean_department_name(body.name)
    db.commit()
    return _overview(db, row, me.user)


@router.delete("/{department_id}")
def delete_department(
    department_id: int, me: Session = Depends(current_director), db: DbSession = Depends(get_db)
) -> dict:
    """Its members belong to no department after; their Pages and videos stay as they are."""
    row = _department(db, department_id)
    db.delete(row)
    db.commit()
    return {"deleted": department_id}


@router.post("/{department_id}/members", status_code=201)
def add_member(
    department_id: int, body: MemberBody, me: Session = Depends(current_director), db: DbSession = Depends(get_db)
) -> dict:
    """Adds a member who exists (`user_id`) or makes one (`email`, `name`, `password`, as on Người dùng)."""
    row = _department(db, department_id)
    if _headcount(db, row) >= row.seats:
        raise ApiError(409, "seats_full", f"Phòng đã đủ {row.seats} ghế, hãy tăng số ghế hoặc bớt một người")
    if body.user_id is not None:
        user = db.get(User, body.user_id)
        if user is None or not user.is_active:
            raise ApiError(404, "user_not_found", "Không tìm thấy người dùng")
        if user.department_id == row.id:
            raise ApiError(409, "already_member", "Người này đã ở trong phòng")
        if user.department_id is not None:
            raise ApiError(409, "in_other_department", "Người này đang ở phòng khác, hãy bớt khỏi phòng đó trước")
        if departments.pages_owned(db, user.id) > departments.PAGE_LIMIT:
            raise ApiError(
                409,
                "page_limit",
                f"Người này đang giữ hơn {departments.PAGE_LIMIT} Page, hãy nhả bớt trước khi vào phòng",
            )
        user.department_id = row.id
        db.commit()
    elif body.email is not None and body.name is not None and body.password is not None:
        add_user(db, NewUserBody(email=body.email, name=body.name, password=body.password), me.user_id, row.id)
    else:
        raise ApiError(422, "invalid_value", "Hãy chọn một người có sẵn, hoặc nhập email, tên và mật khẩu tạm")
    return _overview(db, row, me.user)


@router.delete("/{department_id}/members/{user_id}")
def remove_member(
    department_id: int, user_id: int, me: Session = Depends(current_director), db: DbSession = Depends(get_db)
) -> dict:
    row = _department(db, department_id)
    _member(db, row, user_id).department_id = None
    db.commit()
    return _overview(db, row, me.user)


def _page_of(db: DbSession, fanpage_id: int) -> Fanpage:
    page = db.get(Fanpage, fanpage_id)
    if page is None:
        raise ApiError(404, "fanpage_not_found", "Không tìm thấy Fanpage")
    return page


@router.get("/{department_id}/members/{user_id}/pages/{fanpage_id}/handover")
def handover(
    department_id: int,
    user_id: int,
    fanpage_id: int,
    recall: bool = False,
    to: int | None = None,
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
) -> dict:
    """What the confirmation says before giving the member the Page (`recall` false), taking it back from them
    (`recall`), or moving it from them straight to the member `to`."""
    row = _department(db, department_id)
    member = _member(db, row, user_id)
    page = _page_of(db, fanpage_id)
    if to is not None:
        target = _check_movable(db, row, member, page, to)
        return departments.handover_preview(db, page, target)
    if recall:
        if page.owner_id != member.id:
            raise ApiError(409, "page_not_of_member", f"Fanpage “{page.name}” không thuộc người này")
        return departments.handover_preview(db, page, me.user)
    _check_giveable(page, me.user_id)
    return departments.handover_preview(db, page, member)


def _check_giveable(page: Fanpage, director_id: int) -> None:
    """The director gives a Page nobody owns or one of their own; a member's or a stranger's Page is not moved (its
    owner, or a recall, lets go of it first)."""
    if page.owner_id is not None and page.owner_id != director_id:
        raise ApiError(409, "page_has_owner", f"Fanpage “{page.name}” đã thuộc một thành viên")


@router.post("/{department_id}/members/{user_id}/pages")
def give_page(
    department_id: int,
    user_id: int,
    body: PageBody,
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
) -> dict:
    """Gives a member a Page nobody owns or one of the director's own. A Page of another member is not moved: the
    director takes it back (`DELETE`) first. At most PAGE_LIMIT a member."""
    row = _department(db, department_id)
    member = _member(db, row, user_id)
    page = _page_of(db, body.fanpage_id)
    _check_giveable(page, me.user_id)
    if page.owner_id != member.id:
        departments.ensure_room_for_page(db, member)
        departments.hand_page(db, page, member, me.user)
    db.commit()
    return _overview(db, row, me.user)


@router.delete("/{department_id}/members/{user_id}/pages/{fanpage_id}")
def recall_page(
    department_id: int,
    user_id: int,
    fanpage_id: int,
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
) -> dict:
    """ "Thu hồi": the member's Page goes back to the director."""
    row = _department(db, department_id)
    member = _member(db, row, user_id)
    page = _page_of(db, fanpage_id)
    if page.owner_id != member.id:
        raise ApiError(409, "page_not_of_member", f"Fanpage “{page.name}” không thuộc người này")
    departments.hand_page(db, page, me.user, me.user)
    db.commit()
    return _overview(db, row, me.user)


class MoveBody(BaseModel):
    to_user_id: int


def _check_movable(db: DbSession, department: Department, holder: User, page: Fanpage, to_user_id: int) -> User:
    """A Page moves from the member who holds it to another member of the same department with room for it."""
    if page.owner_id != holder.id:
        raise ApiError(409, "page_not_of_member", f"Fanpage “{page.name}” không thuộc người này")
    target = _member(db, department, to_user_id)
    if target.id == holder.id:
        raise ApiError(409, "same_member", "Page đang ở chỗ người này rồi")
    departments.ensure_room_for_page(db, target)
    return target


@router.post("/{department_id}/members/{user_id}/pages/{fanpage_id}/move")
def move_page(
    department_id: int,
    user_id: int,
    fanpage_id: int,
    body: MoveBody,
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
) -> dict:
    """Moves a Page from one member straight to another (docs/decisions/2026-12-02-muse-move-page.md): the same hand-over
    as a recall followed by a give, in one step and one log entry."""
    row = _department(db, department_id)
    holder = _member(db, row, user_id)
    page = _page_of(db, fanpage_id)
    target = _check_movable(db, row, holder, page, body.to_user_id)
    departments.hand_page(db, page, target, me.user)
    db.commit()
    return _overview(db, row, me.user)


def _profile_owner(db: DbSession, department: Department, me: Session, user_id: int) -> User:
    """Whose profile the director edits: a member of the department they open, or their own."""
    return me.user if user_id == me.user_id else _member(db, department, user_id)


class ProfileBody(BaseModel):
    name: str


@router.patch("/{department_id}/members/{user_id}")
def rename_member(
    department_id: int,
    user_id: int,
    body: ProfileBody,
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
) -> dict:
    """Changes the name of a member, or of the director (`user_id` is their own id)."""
    row = _department(db, department_id)
    owner = _profile_owner(db, row, me, user_id)
    try:
        owner.name = clean_name(body.name)
    except RuleError as err:
        raise rule_error(err) from None
    db.commit()
    return _overview(db, row, me.user)


@router.post("/{department_id}/members/{user_id}/avatar")
def set_avatar(
    department_id: int,
    user_id: int,
    file: UploadFile = File(...),
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    """Puts a picture on a member, or on the director (`user_id` is their own id)."""
    row = _department(db, department_id)
    owner = _profile_owner(db, row, me, user_id)
    avatars.save(storage, owner, file.file.read(avatars.MAX_BYTES + 1))
    db.commit()
    return _overview(db, row, me.user)


@router.delete("/{department_id}/members/{user_id}/avatar")
def clear_avatar(
    department_id: int,
    user_id: int,
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    row = _department(db, department_id)
    avatars.clear(storage, _profile_owner(db, row, me, user_id))
    db.commit()
    return _overview(db, row, me.user)


class LinkBody(BaseModel):
    url: str


def _photo_from_link(url: str) -> bytes:
    """The photo a link holds, downloaded like a scene's (`remote_media.download`: public addresses only, size limits)."""
    with tempfile.TemporaryDirectory(prefix="reels_avatar_") as folder:
        try:
            media = remote_media.download(url, Path(folder))
        except remote_media.RemoteMediaError as err:
            raise ApiError(400, "avatar_link_failed", str(err)) from None
    if media.photo is None:
        raise ApiError(400, "avatar_link_not_photo", "Link này không phải ảnh")
    return media.photo[0]


@router.post("/{department_id}/members/{user_id}/avatar/link")
def set_avatar_from_link(
    department_id: int,
    user_id: int,
    body: LinkBody,
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    """Like `set_avatar`, from a link to a photo."""
    row = _department(db, department_id)
    owner = _profile_owner(db, row, me, user_id)
    avatars.save(storage, owner, _photo_from_link(body.url))
    db.commit()
    return _overview(db, row, me.user)


@router.post("/{department_id}/members/{user_id}/assistant-avatar/link")
def set_assistant_avatar_from_link(
    department_id: int,
    user_id: int,
    body: LinkBody,
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    row = _department(db, department_id)
    owner = _profile_owner(db, row, me, user_id)
    avatars.save(storage, owner, _photo_from_link(body.url), assistant=True)
    db.commit()
    return _overview(db, row, me.user)


@router.post("/{department_id}/members/{user_id}/assistant-avatar")
def set_assistant_avatar(
    department_id: int,
    user_id: int,
    file: UploadFile = File(...),
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    """Puts a picture on the Muse assistant of a member, or of the director (the "Trợ lý riêng" box)."""
    row = _department(db, department_id)
    owner = _profile_owner(db, row, me, user_id)
    avatars.save(storage, owner, file.file.read(avatars.MAX_BYTES + 1), assistant=True)
    db.commit()
    return _overview(db, row, me.user)


@router.delete("/{department_id}/members/{user_id}/assistant-avatar")
def clear_assistant_avatar(
    department_id: int,
    user_id: int,
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> dict:
    row = _department(db, department_id)
    avatars.clear(storage, _profile_owner(db, row, me, user_id), assistant=True)
    db.commit()
    return _overview(db, row, me.user)


class LabelBody(BaseModel):
    label: str


@router.patch("/{department_id}/members/{user_id}/connections/{connection_id}")
def rename_connection(
    department_id: int,
    user_id: int,
    connection_id: int,
    body: LabelBody,
    me: Session = Depends(current_director),
    db: DbSession = Depends(get_db),
) -> dict:
    """The director names a member's connection ("Muse 1"), so the cards of five muse tell apart."""
    row = _department(db, department_id)
    member = _member(db, row, user_id)
    connection = db.scalar(
        select(McpConnection).join(Session).where(McpConnection.id == connection_id, Session.user_id == member.id)
    )
    if connection is None:
        raise ApiError(404, "connection_not_found", "Không tìm thấy kết nối của người này")
    connection.label = clean_label(body.label)
    db.commit()
    return _overview(db, row, me.user)


@router.get("/{department_id}/pages")
def pages_of_department(
    department_id: int, me: Session = Depends(current_member), db: DbSession = Depends(get_db)
) -> list[dict]:
    """The Page map: every Page a member of the department owns, one row each. A member reads only their own Pages."""
    row = _department(db, department_id)
    if not me.user.is_director and me.user.department_id != row.id:
        raise ApiError(404, "department_not_found", "Không tìm thấy phòng")
    query = (
        select(Fanpage)
        .join(User, User.id == Fanpage.owner_id)
        .where(User.department_id == row.id)
        .options(joinedload(Fanpage.owner))
        .order_by(User.created_at, User.id, Fanpage.id)
    )
    if not me.user.is_director:
        query = query.where(Fanpage.owner_id == me.user_id)
    return departments.page_map(db, list(db.scalars(query)))
