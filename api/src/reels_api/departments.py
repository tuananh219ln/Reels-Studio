"""Departments (docs/decisions/2026-12-02-departments.md): the director's members ("muse"), each with a few Pages."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from .errors import ApiError
from .models import Fanpage, User

# Pages one member of a department owns at most (the owner's choice: a muse looks after two Pages).
PAGE_LIMIT = 2


def pages_owned(db: DbSession, user_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Fanpage).where(Fanpage.owner_id == user_id)) or 0


def ensure_room_for_page(db: DbSession, user: User) -> None:
    """A member of a department takes at most PAGE_LIMIT Pages; a member of none is not limited."""
    if user.department_id is not None and pages_owned(db, user.id) >= PAGE_LIMIT:
        raise ApiError(409, "page_limit", f"Mỗi thành viên trong phòng chỉ nhận tối đa {PAGE_LIMIT} Page")


def token_state(page: Fanpage) -> str:
    """What the last check of the Page's token found: "error", "ok" or "unchecked"."""
    if page.check_error:
        return "error"
    return "ok" if page.checked_at else "unchecked"
