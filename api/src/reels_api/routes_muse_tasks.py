"""Tasks for the members of a department: the director gives them, a member starts and finishes their own
(docs/decisions/2026-12-02-muse-tasks.md). The member's assistant does the same through MCP."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import joinedload

from . import muse_tasks, telegram
from .db import get_db
from .errors import ApiError
from .models import MuseTask, Session, User
from .routes_departments import current_director
from .sessions import current_member

router = APIRouter(prefix="/api/muse-tasks")

LIST_LIMIT = 200


class NewTaskBody(BaseModel):
    kind: str
    assignee_id: int | None = None
    body: str = ""
    fanpage_id: int | None = None
    video_id: int | None = None
    count: int | None = None


class StatusBody(BaseModel):
    status: str
    result: str = ""


def _task_link(task: MuseTask) -> str | None:
    return telegram.app_link(f"/videos/{task.video_id}") if task.video_id else telegram.app_link("/muse")


@router.get("")
def list_tasks(
    status: str = "",
    assignee_id: int | None = None,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
) -> list[dict]:
    """The director reads every task; a member reads their own. `status` keeps one status, `assignee_id` one member."""
    query = (
        select(MuseTask)
        .options(joinedload(MuseTask.assignee), joinedload(MuseTask.fanpage))
        .order_by(MuseTask.id.desc())
        .limit(LIST_LIMIT)
    )
    if not me.user.is_director:
        query = query.where(MuseTask.assignee_id == me.user_id)
    elif assignee_id is not None:
        query = query.where(MuseTask.assignee_id == assignee_id)
    if status in muse_tasks.STATUSES:
        query = query.where(MuseTask.status == status)
    return [muse_tasks.payload(task) for task in db.scalars(query)]


@router.post("", status_code=201)
def create_task(body: NewTaskBody, me: Session = Depends(current_director), db: DbSession = Depends(get_db)) -> dict:
    task = muse_tasks.create(
        db, me.user, body.kind, body.assignee_id, body.body, body.fanpage_id, body.video_id, body.count
    )
    assignee = db.get(User, task.assignee_id)
    summary = muse_tasks.KINDS[task.kind] + (f": {task.body}" if task.body else "")
    telegram.tell_task(assignee, f"{me.user.name} giao: {summary}", _task_link(task))
    return muse_tasks.payload(task)


@router.patch("/{task_id}")
def update_task(
    task_id: int, body: StatusBody, me: Session = Depends(current_member), db: DbSession = Depends(get_db)
) -> dict:
    """The assignee starts ("doing") or finishes ("done", with a note) a task; the director may also cancel
    ("cancelled") any open one."""
    task = db.get(MuseTask, task_id)
    if task is None or (task.assignee_id != me.user_id and not me.user.is_director):
        raise ApiError(404, "task_not_found", "Không tìm thấy việc")
    if body.status == "cancelled":
        if not me.user.is_director:
            raise ApiError(403, "director_only", "Chỉ giám đốc mới huỷ việc")
        return muse_tasks.payload(muse_tasks.cancel(db, task))
    return muse_tasks.payload(muse_tasks.advance(db, task, body.status, body.result))
