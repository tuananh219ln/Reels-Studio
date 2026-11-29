"""The "Tự viết" script in the create dialog: what it parses to (preview), "Import .txt", and the optional AI step
that turns a raw transcript into the format ("Chia cảnh từ lời đọc", a job). None of these makes a video: that is
`POST /api/videos` with the two boxes the member has read.
"""

from dataclasses import asdict
from pathlib import PurePath

from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from . import llm, outro, qc_config, script_split, script_text
from .db import get_db
from .errors import ApiError
from .models import Job, KnowledgeTopic, Session
from .script_text import ScriptScene
from .sessions import current_member
from .uploads import read_limited

router = APIRouter(prefix="/api/video-scripts")

MAX_IMPORT_BYTES = 50 * 1024
TOO_LARGE = "File lớn quá, tối đa 50 KB"


class PreviewBody(BaseModel):
    topic: str = ""
    script: str = ""
    knowledge_topic_id: int | None = None


class SplitBody(BaseModel):
    text: str
    knowledge_topic_id: int


def invalid(message: str) -> ApiError:
    return ApiError(422, "invalid_value", message)


def describe(group: KnowledgeTopic | None, title: ScriptScene, scenes: list[ScriptScene]) -> dict:
    """What a video made from these scenes would be: how many scenes, how long about, what to look at first. `error`
    is what would refuse it. `scenes` are the member's own blocks; `scene_count` counts those the video keeps, without
    the closing scene the group may add."""
    config = qc_config.of(group.qc_config if group is not None else None)
    closing, content = None, scenes
    if group is not None and group.outro_cta and scenes:
        closing = outro.SECONDS
        # As outro.add does for a member's script: a last scene that only asks to follow makes way for it.
        if len(scenes) > 1 and outro.is_only_call_to_action(scenes[-1].text, scenes[-1].voice):
            content = scenes[:-1]
    found = script_text.review(
        title,
        content,
        group.banned_words if group is not None else [],
        qc_config.range_of(config, "total_seconds"),
        qc_config.range_of(config, "scene_count"),
        closing,
    )
    return {
        "title": asdict(title),
        "scenes": [asdict(scene) for scene in scenes],
        "scene_count": len(content),
        "max_scenes": script_text.MAX_SCENES,
        "closing_scene": closing is not None,
        "seconds": found.seconds,
        "error": script_text.too_many(len(scenes)),
        "warnings": found.warnings,
    }


@router.post("/preview")
def preview(body: PreviewBody, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    """The two boxes as the video would read them. Nothing is saved."""
    script = script_text.normalise(body.script)
    if len(script) > script_text.MAX_SCRIPT_LENGTH or len(body.topic) > script_text.MAX_SCRIPT_LENGTH:
        message = f"Kịch bản dài quá {script_text.MAX_SCRIPT_LENGTH} ký tự"
        return describe(None, ScriptScene(), []) | {"error": message, "warnings": []}
    group = db.get(KnowledgeTopic, body.knowledge_topic_id) if body.knowledge_topic_id else None
    return describe(group, script_text.parse_title(body.topic), script_text.parse_script(script))


@router.post("/import")
def import_file(file: UploadFile = File(...), me: Session = Depends(current_member)) -> dict:
    """A .txt file for the dialog: whether it is in the format already (then `topic` and `script` are its two boxes)
    or a raw transcript (`text` alone, to paste as it is or to split with the AI)."""
    name = PurePath((file.filename or "").replace("\\", "/")).name
    if not name.lower().endswith(".txt"):
        raise invalid("Chỉ nhận file .txt")
    data = read_limited(file, MAX_IMPORT_BYTES, TOO_LARGE)
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise invalid("File phải là chữ UTF-8: hãy lưu lại file với bảng mã UTF-8") from None
    text = script_text.normalise(text).strip("\n")
    if "\x00" in text:
        raise invalid("File không phải file chữ")
    if not text.strip():
        raise invalid("File trống")
    formatted = script_text.is_formatted(text)
    topic, script = script_text.split_first_block(text) if formatted else ("", "")
    return {"name": name[: -len(".txt")], "formatted": formatted, "text": text, "topic": topic, "script": script}


def _split_payload(job: Job) -> dict:
    return {"id": job.id, "status": job.status, "error": job.error, "result": (job.params or {}).get("result")}


@router.post("/split", status_code=201)
def split(body: SplitBody, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    """ "Chia cảnh từ lời đọc": queues one AI call on a raw transcript, with the group's prompt and banned words."""
    text = script_text.normalise(body.text).strip()
    if not text:
        raise invalid("File trống")
    if len(text.encode()) > MAX_IMPORT_BYTES:
        raise invalid(TOO_LARGE)
    group = db.get(KnowledgeTopic, body.knowledge_topic_id)
    if group is None:
        raise invalid("Hãy chọn nhóm chủ đề")
    if reason := llm.problem(llm.active_target(db)):
        raise ApiError(409, "llm_not_ready", reason)
    if script_split.waiting_of(db, me.user_id) is not None:
        raise ApiError(409, "split_busy", "Bạn đang có một file chờ AI chia cảnh")
    job = script_split.enqueue(db, group.id, me.user_id, text)
    db.commit()
    return _split_payload(job)


@router.get("/split/{job_id}")
def split_status(job_id: int, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    job = db.get(Job, job_id)
    if job is None or job.kind != script_split.JOB_KIND or job.created_by_id != me.user_id:
        raise ApiError(404, "job_not_found", "Không tìm thấy job")
    return _split_payload(job)
