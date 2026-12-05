""" "Dựng cảnh" of a "Săn Sale Build PC" video (buildpc_jobs.py): the narration, then every scene as a "Cảnh động"."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DbSession

from . import buildpc_jobs
from .db import get_db
from .models import Session
from .routes_videos import _saved
from .sessions import current_member
from .videos import lock_video

router = APIRouter(prefix="/api/buildpc")


@router.post("/{video_id}/build")
def build_scenes(video_id: int, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    """Starts the chain: narration first when some is missing, then one motion job per scene. A video has one job at a
    time, so each scene's job is queued when the one before it has finished."""
    video = lock_video(db, video_id)
    buildpc_jobs.start(db, video, me)
    return _saved(db, video)
