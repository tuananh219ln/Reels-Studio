""" "Đồng bộ sheet" on Affiliate › Sản phẩm: a member connects their own Google Sheet, asks for a reading and decides on
the links it would change. The worker reads the sheet (sheet_sync.py); no request here calls Google."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DbSession

from . import google_sheets, sheet_sync
from .db import get_db
from .errors import ApiError
from .models import AffiliateProduct, KnowledgeTopic, Session, SheetConnection
from .ownership import can_add_products, ensure_can_add_products
from .routes_videos import invalid
from .sessions import current_member, now

router = APIRouter(prefix="/api/sheet-sync")


class ConnectBody(BaseModel):
    link: str
    tab: str = sheet_sync.DEFAULT_TAB
    knowledge_topic_id: int


class LinksBody(BaseModel):
    product_ids: list[int]
    accept: bool  # true: take the sheet's link; false: keep the saved one


def _mine(db: DbSession, user_id: int) -> SheetConnection | None:
    return db.scalar(select(SheetConnection).where(SheetConnection.owner_id == user_id))


def _waiting(db: DbSession, user_id: int) -> list[AffiliateProduct]:
    rows = db.scalars(
        select(AffiliateProduct)
        .where(AffiliateProduct.created_by_id == user_id, AffiliateProduct.pending_link.is_not(None))
        .order_by(AffiliateProduct.sub_id2, AffiliateProduct.id)
    )
    return [row for row in rows if not row.pending_link.get("dismissed")]


def _connection_payload(connection: SheetConnection) -> dict:
    return {
        "link": f"https://docs.google.com/spreadsheets/d/{connection.spreadsheet_id}",
        "tab": connection.tab,
        "knowledge_topic_id": connection.knowledge_topic_id,
        "topic": connection.topic.name,
        "busy": sheet_sync.busy(connection),
        "synced_at": connection.synced_at.isoformat() if connection.synced_at else None,
        "error": connection.error,
        "result": connection.result,
    }


def _payload(db: DbSession, user_id: int) -> dict:
    """The server's service account (whom to share the sheet with), the member's connection and the links waiting."""
    email, problem = None, None
    try:
        robot = google_sheets.account()
        email = robot.email if robot else None
    except google_sheets.SheetsError as err:
        problem = err.message
    connection = _mine(db, user_id)
    topics = db.scalars(select(KnowledgeTopic).order_by(KnowledgeTopic.name))
    return {
        "configured": email is not None,
        "email": email,
        "problem": problem,
        "every_minutes": int(sheet_sync.EVERY.total_seconds() // 60),
        "default_tab": sheet_sync.DEFAULT_TAB,
        "connection": _connection_payload(connection) if connection else None,
        # Only the member's own groups take new products (decision 2026-11-25).
        "topics": [{"id": one.id, "name": one.name} for one in topics if can_add_products(one, user_id)],
        "waiting": [
            {
                "product_id": product.id,
                "name": product.name,
                "sub_id2": product.sub_id2,
                "current_url": product.url,
                "new_url": product.pending_link["url"],
                # The sheet's link is another Shopee item: its name and figures come with it.
                "new_name": product.pending_link["fields"].get("name"),
            }
            for product in _waiting(db, user_id)
        ],
    }


@router.get("")
def status(me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    return _payload(db, me.user_id)


@router.put("")
def connect(body: ConnectBody, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    """Connect (or change) the member's sheet and ask for a first reading."""
    sheet = google_sheets.spreadsheet_id(body.link)
    if sheet is None:
        raise invalid("Dán link của Google Trang tính (https://docs.google.com/spreadsheets/d/…)")
    tab = body.tab.strip() or sheet_sync.DEFAULT_TAB
    if len(tab) > 100:
        raise invalid("Tên tab dài quá 100 ký tự")
    topic = db.get(KnowledgeTopic, body.knowledge_topic_id)
    if topic is None:
        raise invalid("Nhóm chủ đề không còn tồn tại")
    ensure_can_add_products(topic, me.user_id)
    other = db.scalar(select(SheetConnection).where(SheetConnection.spreadsheet_id == sheet))
    if other is not None and other.owner_id != me.user_id:
        raise ApiError(409, "sheet_taken", "Sheet này đã được thành viên khác kết nối: mỗi người dùng sheet của mình")
    connection = _mine(db, me.user_id)
    if connection is None:
        connection = SheetConnection(owner_id=me.user_id)
        db.add(connection)
    elif (connection.spreadsheet_id, connection.tab) != (sheet, tab):
        # Another sheet: what the last one said does not describe it.
        connection.synced_at = connection.finished_at = connection.error = connection.result = None
    connection.spreadsheet_id, connection.tab, connection.knowledge_topic_id = sheet, tab, topic.id
    connection.requested_at = now()
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ApiError(409, "sheet_taken", "Sheet này vừa được kết nối, tải lại trang rồi thử lại") from None
    db.refresh(connection)
    return _payload(db, me.user_id)


@router.post("/sync")
def sync_now(me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    """ "Đồng bộ ngay": the worker reads the sheet in its next round."""
    connection = _mine(db, me.user_id)
    if connection is None:
        raise ApiError(404, "no_sheet", "Bạn chưa kết nối sheet nào")
    connection.requested_at = now()
    db.commit()
    return _payload(db, me.user_id)


@router.delete("")
def disconnect(me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    """The products stay as they are; the links still waiting are forgotten."""
    connection = _mine(db, me.user_id)
    if connection is not None:
        for product in db.scalars(
            select(AffiliateProduct).where(
                AffiliateProduct.created_by_id == me.user_id, AffiliateProduct.pending_link.is_not(None)
            )
        ):
            product.pending_link = None
        db.delete(connection)
        db.commit()
    return _payload(db, me.user_id)


@router.post("/links")
def decide_links(body: LinksBody, me: Session = Depends(current_member), db: DbSession = Depends(get_db)) -> dict:
    """Take or keep the saved link of the member's own products waiting on one."""
    mine = {product.id: product for product in _waiting(db, me.user_id)}
    chosen = [mine.get(product_id) for product_id in dict.fromkeys(body.product_ids)]
    if not chosen or any(product is None for product in chosen):
        raise ApiError(404, "no_waiting_link", "Không còn link nào đang chờ cho sản phẩm này, tải lại trang")
    for product in chosen:
        if body.accept:
            sheet_sync.accept_link(db, product)
        else:
            product.pending_link = {**product.pending_link, "dismissed": True}
    db.commit()
    return _payload(db, me.user_id)
