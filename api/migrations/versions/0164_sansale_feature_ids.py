"""Every "Tính năng" scene of a stored Săn Sale episode gets an id, its voice lines and made voices are keyed by that id
instead of its number, and it is marked "legacy" so it renders as before
(docs/decisions/2026-12-07-sansale-scene-photos.md).

The fingerprint of the last render does not change (sansale.signature reads a feature's line by its place).

Revision ID: 0164
Revises: 0163
Create Date: 2026-12-07
"""

import secrets

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0164"
down_revision = "0163"
branch_labels = None
depends_on = None

videos = sa.table("videos", sa.column("id", sa.Integer), sa.column("sansale", postgresql.JSONB))


def keyed(sansale: dict) -> dict | None:
    """`videos.sansale` with ids, or None when it has no feature to give one."""
    episode = sansale.get("episode") or {}
    features = episode.get("features")
    if not features or all(item.get("id") for item in features):
        return None
    features = [{**item, "id": item.get("id") or f"f_{secrets.token_hex(3)}"} for item in features]
    keys = {f"f{number}": f"f:{item['id']}" for number, item in enumerate(features, 1)}
    episode = {**episode, "features": features, "feature_mode": episode.get("feature_mode") or "legacy"}
    if voice := episode.get("voice"):
        lines = {keys.get(key, key): text for key, text in (voice.get("lines") or {}).items()}
        episode["voice"] = {**voice, "lines": lines}
    result = {**sansale, "episode": episode}
    if made := sansale.get("voice_made"):
        result["voice_made"] = {keys.get(key, key): value for key, value in made.items()}
    return result


def upgrade() -> None:
    connection = op.get_bind()
    rows = connection.execute(sa.select(videos.c.id, videos.c.sansale).where(videos.c.sansale.is_not(None))).all()
    for row in rows:
        changed = keyed(row.sansale or {})
        if changed:
            connection.execute(videos.update().where(videos.c.id == row.id).values(sansale=changed))


def downgrade() -> None:
    """The ids stay (they are ignored); the voices go back to being keyed by number."""
    connection = op.get_bind()
    rows = connection.execute(sa.select(videos.c.id, videos.c.sansale).where(videos.c.sansale.is_not(None))).all()
    for row in rows:
        sansale = row.sansale or {}
        episode = sansale.get("episode") or {}
        features = episode.get("features")
        if not features:
            continue
        keys = {f"f:{item['id']}": f"f{number}" for number, item in enumerate(features, 1) if item.get("id")}
        if voice := episode.get("voice"):
            lines = {keys.get(key, key): text for key, text in (voice.get("lines") or {}).items()}
            sansale = {**sansale, "episode": {**episode, "voice": {**voice, "lines": lines}}}
        if made := sansale.get("voice_made"):
            sansale = {**sansale, "voice_made": {keys.get(key, key): value for key, value in made.items()}}
        connection.execute(videos.update().where(videos.c.id == row.id).values(sansale=sansale))
