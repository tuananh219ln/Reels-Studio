"""Members' pictures, shown beside their names everywhere (docs/decisions/2026-12-02-member-avatar.md). They are set by
the director from /muse (`routes_departments`)."""

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session as DbSession

from .db import get_db
from .errors import ApiError
from .models import Session, User
from .sessions import current_member
from .storage import DirectoryStorage, get_storage

router = APIRouter(prefix="/api/avatars")


@router.get("/{user_id}")
def avatar(
    user_id: int,
    me: Session = Depends(current_member),
    db: DbSession = Depends(get_db),
    storage: DirectoryStorage = Depends(get_storage),
) -> FileResponse:
    user = db.get(User, user_id)
    if user is None or not user.avatar_key or not storage.exists(user.avatar_key):
        raise ApiError(404, "avatar_not_found", "Người này chưa có ảnh đại diện")
    return FileResponse(
        storage.path(user.avatar_key),
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=86400"},
    )
