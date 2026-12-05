"""Members' pictures, shown beside their names everywhere, and the picture of the director's own Muse assistant
(docs/decisions/2026-12-02-member-avatar.md). They are set by the director from /muse (`routes_departments`)."""

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session as DbSession

from . import avatars
from .db import get_db
from .errors import ApiError
from .models import Session, User
from .sessions import current_member
from .storage import DirectoryStorage, get_storage

router = APIRouter(prefix="/api/avatars")


def _picture(db: DbSession, storage: DirectoryStorage, user_id: int, assistant: bool) -> FileResponse:
    user = db.get(User, user_id)
    key = avatars.key_of(user, assistant) if user else None
    if not key or not storage.exists(key):
        raise ApiError(404, "avatar_not_found", "Chưa có ảnh đại diện")
    return FileResponse(
        storage.path(key),
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=86400"},
    )


@router.get("/{user_id}")
def avatar(
    user_id: int,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> FileResponse:
    return _picture(db, storage, user_id, False)


@router.get("/{user_id}/assistant")
def assistant_avatar(
    user_id: int,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> FileResponse:
    return _picture(db, storage, user_id, True)
