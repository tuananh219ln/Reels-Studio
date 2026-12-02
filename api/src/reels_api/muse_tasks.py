"""Tasks the director gives the members of a department (docs/decisions/2026-12-02-muse-tasks.md)."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from .errors import ApiError
from .models import Fanpage, MuseTask, User, Video
from .sessions import now

KINDS = {
    "make_videos": "Làm video",
    "fill_footage": "Bổ sung tư liệu",
    "fix_video": "Sửa video",
    "custom": "Việc khác",
}
OPEN = ("pending", "doing")
STATUSES = ("pending", "doing", "done", "cancelled")
BODY_LIMIT = 1000
COUNT_LIMIT = 20


def payload(task: MuseTask) -> dict:
    return {
        "id": task.id,
        "assignee": {"id": task.assignee_id, "name": task.assignee.name},
        "kind": task.kind,
        "kind_label": KINDS[task.kind],
        "body": task.body,
        "count": task.count,
        "fanpage": {"id": task.fanpage_id, "name": task.fanpage.name} if task.fanpage else None,
        "video_id": task.video_id,
        "status": task.status,
        "result": task.result,
        "created_at": task.created_at.isoformat(),
        "started_at": task.started_at.isoformat() if task.started_at else None,
        "done_at": task.done_at.isoformat() if task.done_at else None,
    }


def create(
    db: DbSession,
    director: User,
    kind: str,
    assignee_id: int | None,
    body: str,
    fanpage_id: int | None,
    video_id: int | None,
    count: int | None,
) -> MuseTask:
    """Gives a member a task and commits. A fix of a video with no assignee goes to the member who made the video."""
    if kind not in KINDS:
        raise ApiError(422, "invalid_value", "Loại việc không hợp lệ")
    body = body.strip()
    if len(body) > BODY_LIMIT:
        raise ApiError(422, "invalid_value", f"Nội dung việc tối đa {BODY_LIMIT} ký tự")
    video = None
    if video_id is not None:
        video = db.get(Video, video_id)
        if video is None:
            raise ApiError(404, "video_not_found", "Không tìm thấy video")
    if kind == "fix_video" and video is None:
        raise ApiError(422, "invalid_value", "Việc sửa video cần chọn video")
    if kind != "fill_footage" and not body:
        raise ApiError(422, "invalid_value", "Hãy ghi nội dung việc")
    if assignee_id is None and video is not None:
        assignee_id = video.created_by_id
    assignee = db.get(User, assignee_id) if assignee_id is not None else None
    if assignee is None or not assignee.is_active or assignee.department_id is None:
        raise ApiError(422, "invalid_value", "Hãy chọn một nhân viên trong phòng")
    if count is not None:
        if kind != "make_videos":
            count = None
        elif not 1 <= count <= COUNT_LIMIT:
            raise ApiError(422, "invalid_value", f"Số video từ 1 đến {COUNT_LIMIT}")
    page = None
    if fanpage_id is not None:
        page = db.get(Fanpage, fanpage_id)
        if page is None or page.owner_id != assignee.id:
            raise ApiError(422, "invalid_value", "Page này không phải của nhân viên được giao")
    task = MuseTask(
        department_id=assignee.department_id,
        assignee_id=assignee.id,
        created_by_id=director.id,
        fanpage_id=page.id if page else None,
        video_id=video.id if video else None,
        kind=kind,
        body=body,
        count=count,
    )
    db.add(task)
    db.commit()
    return task


def own_task(db: DbSession, user_id: int, task_id: int) -> MuseTask:
    task = db.get(MuseTask, task_id)
    if task is None or task.assignee_id != user_id:
        raise ApiError(404, "task_not_found", "Không tìm thấy việc của bạn")
    return task


def advance(db: DbSession, task: MuseTask, status: str, result: str = "") -> MuseTask:
    """The assignee starts a task (pending → doing) or finishes it (pending or doing → done, with a note)."""
    if status not in ("doing", "done"):
        raise ApiError(422, "invalid_value", "Trạng thái chỉ là “doing” hoặc “done”")
    if task.status not in OPEN:
        raise ApiError(409, "task_closed", "Việc này đã xong hoặc đã huỷ")
    if status == "doing" and task.status == "doing":
        raise ApiError(409, "already_doing", "Việc này đang làm rồi")
    result = result.strip()
    if len(result) > BODY_LIMIT:
        raise ApiError(422, "invalid_value", f"Ghi chú kết quả tối đa {BODY_LIMIT} ký tự")
    moment: datetime = now()
    if task.started_at is None:
        task.started_at = moment
    task.status = status
    if status == "done":
        task.done_at = moment
        task.result = result
    db.commit()
    return task


def cancel(db: DbSession, task: MuseTask) -> MuseTask:
    if task.status not in OPEN:
        raise ApiError(409, "task_closed", "Việc này đã xong hoặc đã huỷ")
    task.status = "cancelled"
    task.done_at = now()
    db.commit()
    return task


def counts(db: DbSession, user_ids: list[int]) -> dict[int, dict[str, int]]:
    """Each member's tasks by status, for the cards on /muse."""
    from sqlalchemy import func

    found: dict[int, dict[str, int]] = {}
    rows = db.execute(
        select(MuseTask.assignee_id, MuseTask.status, func.count())
        .where(MuseTask.assignee_id.in_(user_ids))
        .group_by(MuseTask.assignee_id, MuseTask.status)
    ).all()
    for user_id, status, count in rows:
        found.setdefault(user_id, {})[status] = count
    return found
