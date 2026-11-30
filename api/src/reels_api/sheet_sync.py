"""A member's private Google Sheet of products, read into their own stock (docs/decisions/2026-11-30-sheet-sync.md).

One way, sheet to app. The worker reads each connected sheet when its owner asks ("Đồng bộ ngay") and every EVERY, never
a request. Rows are matched to the owner's products by Sub_id2 (a product listed before, by the same Shopee item in the
chosen group, takes the code); the bottom-most of rows with one code counts, and a row with no affiliate link is passed
over. New products are drafts. Figures follow the sheet, an approved product keeping its approval while it meets the
rules. **A new link where the product has another one waits for the owner** (`pending_link`): comments already up follow
a product's link, so one wrong cell must not rewrite them. A row taken out of the sheet changes nothing."""

import logging
import re
import unicodedata
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import sessionmaker

from . import affiliate, config, google_sheets, shopee
from .errors import ApiError
from .google_sheets import Cell, SheetsError
from .models import AffiliateProduct, KnowledgeTopic, SheetConnection
from .ownership import can_add_products
from .sessions import now

log = logging.getLogger("reels_api.sheet_sync")

EVERY = timedelta(minutes=30)
# A reading that has not ended this long after it began is taken for lost (a restart), not shown as still going.
STALE_AFTER = timedelta(minutes=2)
DEFAULT_TAB = "TONG_HOP"
MAX_ROWS = 2000
MAX_ERRORS = 50
MAX_NAME_LENGTH = 300
MAX_SHOP_NAME_LENGTH = 200
MAX_TEXT_LENGTH = 1000
MAX_URL_LENGTH = 2000
MAX_COUNT = 1_000_000_000
# Shopee joins the sub ids of an order with "-", so a code holds letters and digits only.
CODE = re.compile(r"^[A-Za-z0-9]{1,50}$")
# The sheet's columns, read by their name in the header row, in any order.
COLUMNS = {
    "sub_id1": "Sub_id1",
    "sub_id2": "Sub_id2",
    "name": "Tên sản phẩm",
    "page_url": "Link gốc",
    "url": "Link affiliate",
    "price": "Giá niêm yết",
    "commission_rate": "% hoa hồng",
    "xtra_rate": "% Xtra",
    "sold": "Đã bán",
    "rating": "Rating",
    "shop": "Shop",
    "note": "Ghi chú",
    "image_url": "Link ảnh",
    "hook": "Hook",
    "benefit1": "Lợi ích 1",
    "benefit2": "Lợi ích 2",
    "benefit3": "Lợi ích 3",
}
REQUIRED = ("sub_id2", "name", "page_url", "url", "price", "commission_rate")
BENEFITS = ("benefit1", "benefit2", "benefit3")
# "GIẤY POSY (Mall) — giá dao động…": the shop's type in a bracket, a remark after a dash or in a bracket of doubt.
SHOP_REMARK = re.compile(r"\s+[—–]\s+")
BRACKET = re.compile(r"\(([^()]*)\)")
# A bracket holding one of these talks about the shop's type, so it is no part of the name.
SHOP_TYPE_WORDS = ("mall", "yêu thích", "shop thường", "chưa")
SHOP_TYPES = {
    "mall": "mall",
    "shopee mall": "mall",
    "yêu thích+": "preferred_plus",
    "shop yêu thích+": "preferred_plus",
    "yêu thích": "preferred",
    "shop yêu thích": "preferred",
    "thường": "other",
    "shop thường": "other",
}
LINK_KEYS = ("url", "page_url", "shopee_item_id")


class RowError(Exception):
    """Why one row is left out, shown to its owner."""


@dataclass(frozen=True)
class Row:
    number: int  # as the sheet numbers it
    fields: dict  # AffiliateProduct's columns


def _key(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).lstrip("﻿").lower().split())


def _number(cell: Cell, read=affiliate.money) -> float | None:
    """A price or a count; `read` reads a cell holding text (`affiliate.amount` for a figure with decimals)."""
    raw, shown = cell
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return float(raw)
    return read(shown.strip().removesuffix("+"))


def _percent(cell: Cell) -> float | None:
    raw, shown = cell
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        # A cell formatted as a percent holds 0.05 and shows "5%"; a plain 5 means 5%.
        return round(raw * 100, 2) if shown.strip().endswith("%") else float(raw)
    return affiliate.amount(shown)


def _text(value: str, limit: int, label: str) -> str:
    value = " ".join(value.split())
    if len(value) > limit:
        raise RowError(f"{label} dài quá {limit} ký tự")
    return value


def _link(value: str, label: str) -> str:
    value = value.strip()
    if len(value) > MAX_URL_LENGTH or not value.startswith(("https://", "http://")) or any(c.isspace() for c in value):
        raise RowError(f"{label} phải là địa chỉ web bắt đầu bằng https://")
    return value


def _code(value: str, label: str) -> str:
    if not CODE.match(value):
        raise RowError(f"{label} chỉ gồm chữ không dấu và số, viết liền, tối đa 50 ký tự")
    return value


def split_shop(cell: str) -> tuple[str, str, str]:
    """A sheet's "Shop" cell as (name, type, remark). The type is "unknown" unless a bracket names it; any other
    bracket, and a hyphen, stay in the name."""
    name, *after = SHOP_REMARK.split(" ".join(cell.split()), maxsplit=1)
    kinds: list[str] = []
    remarks: list[str] = []

    def take(found: re.Match) -> str:
        inner = found.group(1).strip()
        if kind := SHOP_TYPES.get(_key(inner)):
            kinds.append(kind)
        elif any(word in _key(inner) for word in SHOP_TYPE_WORDS):
            remarks.append(inner)
        else:
            return found.group(0)
        return ""

    kept = " ".join(BRACKET.sub(take, name).split())
    return kept or name, kinds[-1] if kinds else "unknown", " · ".join([*remarks, *after])


def _fields(cells: dict[str, Cell]) -> dict:
    """One row as a product's columns; a column the sheet lacks, or an empty figure, is left out. Raises RowError."""

    def shown(name: str) -> str:
        return cells.get(name, ("", ""))[1].strip()

    name = _text(shown("name"), MAX_NAME_LENGTH, "Tên sản phẩm")
    if not name:
        raise RowError("Thiếu tên sản phẩm")
    page_url = _link(shown("page_url"), "Link gốc")
    item_id = shopee.item_id_of(page_url)
    if item_id is None:
        raise RowError("Link gốc phải là link trang sản phẩm Shopee")
    url = _link(shown("url"), "Link affiliate")
    if not shopee.has_link(url):
        raise RowError("Link affiliate phải là link Shopee")
    price = _number(cells["price"]) if shown("price") else None
    if price is None or not 0 < price <= MAX_COUNT:
        raise RowError("Giá niêm yết không đọc được")
    rate = _percent(cells["commission_rate"]) if shown("commission_rate") else None
    if rate is None or not 0 <= rate <= 100:
        raise RowError("% hoa hồng không đọc được")
    fields = {
        "sub_id2": _code(shown("sub_id2"), "Sub_id2"),
        "name": name,
        "page_url": page_url,
        "shopee_item_id": item_id,
        "url": url,
        "price": round(price),
        "commission_rate": round(rate, 2),
    }
    if shown("sub_id1"):
        fields["sub_id1"] = _code(shown("sub_id1"), "Sub_id1")
    if shown("xtra_rate"):
        xtra = _percent(cells["xtra_rate"])
        if xtra is None or not 0 <= xtra <= rate:
            raise RowError("% Xtra không đọc được hoặc cao hơn % hoa hồng")
        fields["xtra_rate"] = round(xtra, 2)
    if shown("sold"):
        sold = _number(cells["sold"])
        if sold is None or not 0 <= sold <= MAX_COUNT:
            raise RowError("Đã bán không đọc được")
        fields["sold"] = round(sold)
    if shown("rating"):
        rating = _number(cells["rating"], affiliate.amount)
        if rating is None or not 0 <= rating <= 5:
            raise RowError("Rating phải từ 0 đến 5")
        fields["rating"] = round(rating, 2)
    remark = ""
    if shown("shop"):
        shop, kind, remark = split_shop(shown("shop"))
        fields["shop_name"], fields["shop_type"] = _text(shop, MAX_SHOP_NAME_LENGTH, "Tên shop"), kind
    if shown("image_url"):
        fields["image_url"] = _link(shown("image_url"), "Link ảnh")
    # Words follow the sheet, emptied ones too: taking "TREO" out of a note brings the product back.
    if "note" in cells or remark:
        # What was written beside the shop's name is a remark too, kept with the note.
        words = " · ".join(part for part in (shown("note"), remark) if part)
        fields["note"] = _text(words, MAX_TEXT_LENGTH, "Ghi chú")
    if "hook" in cells:
        fields["hook"] = _text(shown("hook"), MAX_TEXT_LENGTH, "Hook")
    if any(column in cells for column in BENEFITS):
        benefits = [_text(shown(column), MAX_TEXT_LENGTH, "Lợi ích") for column in BENEFITS]
        fields["benefits"] = [one for one in benefits if one]
    return fields


def parse(grid: list[list[Cell]], tab: str) -> tuple[list[Row], dict]:
    """The rows to bring in, and what was left out: `no_link` rows with no affiliate link, `replaced` rows a lower row
    with the same code replaces, and `errors`. Raises SheetsError when the tab cannot be a product sheet."""
    if not grid:
        raise SheetsError(f"Tab “{tab}” đang trống")
    if len(grid) - 1 > MAX_ROWS:
        raise SheetsError(f"Tab “{tab}” có quá {MAX_ROWS} dòng")
    headers = [_key(shown) for _, shown in grid[0]]
    places = {field: headers.index(_key(label)) for field, label in COLUMNS.items() if _key(label) in headers}
    missing = [COLUMNS[field] for field in REQUIRED if field not in places]
    if missing:
        raise SheetsError(f"Tab “{tab}” thiếu cột: {', '.join(missing)} (tên cột ở dòng đầu tiên)")
    errors: list[dict] = []
    latest: dict[str, tuple[int, dict]] = {}
    replaced = 0
    for number, row in enumerate(grid[1:], start=2):
        cells = {field: row[at] if at < len(row) else ("", "") for field, at in places.items()}
        # A formula dragged down leaves rows holding only its result: those are empty.
        if not any(cells[field][1].strip() for field in ("sub_id2", "name", "page_url", "url")):
            continue
        code = cells["sub_id2"][1].strip()
        if not code:
            errors.append({"row": number, "message": "Thiếu Sub_id2"})
            continue
        replaced += code in latest
        latest[code] = (number, cells)
    rows: list[Row] = []
    no_link = 0
    for number, cells in sorted(latest.values(), key=lambda one: one[0]):
        if not cells["url"][1].strip():
            no_link += 1
            continue
        try:
            rows.append(Row(number, _fields(cells)))
        except RowError as err:
            errors.append({"row": number, "message": str(err)})
    return rows, {"no_link": no_link, "replaced": replaced, "errors": errors}


def _same_item(db: DbSession, owner_id: int, topic_id: int, item_id: int) -> AffiliateProduct | None:
    return db.scalar(
        select(AffiliateProduct).where(
            AffiliateProduct.created_by_id == owner_id,
            AffiliateProduct.knowledge_topic_id == topic_id,
            AffiliateProduct.shopee_item_id == item_id,
        )
    )


def _unapprove_if_failing(product: AffiliateProduct) -> bool:
    if product.status != "approved" or not affiliate.problems(product):
        return False
    product.status, product.checked_at, product.checked_by_id = "draft", None, None
    return True


def _apply(db: DbSession, connection: SheetConnection, row: Row) -> tuple[str, bool]:
    """Bring one row in: ("added" | "updated" | "unchanged", whether it lost its approval). Raises RowError."""
    owner_id, fields = connection.owner_id, dict(row.fields)
    product = db.scalar(
        select(AffiliateProduct).where(
            AffiliateProduct.created_by_id == owner_id, AffiliateProduct.sub_id2 == fields["sub_id2"]
        )
    )
    if product is None:
        product = _same_item(db, owner_id, connection.knowledge_topic_id, fields["shopee_item_id"])
        if product is not None and product.sub_id2 is not None:
            raise RowError(f"Món này đã có trong nhóm với mã “{product.sub_id2}”")
    if product is None:
        new = {"shop_name": "", "shop_type": "unknown", "rating": 0, "sold": 0} | fields
        db.add(
            AffiliateProduct(
                **new, knowledge_topic_id=connection.knowledge_topic_id, platform="shopee", created_by_id=owner_id
            )
        )
        db.flush()
        return "added", False
    other_item = product.shopee_item_id is not None and fields["shopee_item_id"] != product.shopee_item_id
    pending = None
    if other_item or (product.url and fields["url"] != product.url):
        link = {key: fields.pop(key) for key in LINK_KEYS}
        # Another item: its name and figures would sit on the old link, so the whole row waits with it.
        held, fields = (fields, {}) if other_item else ({}, fields)
        before = product.pending_link or {}
        dismissed = bool(before.get("dismissed")) and all(before.get(key) == link[key] for key in LINK_KEYS)
        pending = {**link, "fields": held, "dismissed": dismissed}
    changed = {name for name, value in fields.items() if getattr(product, name) != value}
    for name in changed:
        setattr(product, name, fields[name])
    if product.pending_link != pending:
        product.pending_link = pending
        changed.add("pending_link")
    unapproved = _unapprove_if_failing(product)
    db.flush()
    return "updated" if changed else "unchanged", unapproved


def accept_link(db: DbSession, product: AffiliateProduct) -> None:
    """The owner takes the sheet's new link: it replaces the saved one (with the rest of the row when it is another
    item), and the comments already up follow it. Does not commit."""
    pending = product.pending_link
    link = {key: pending[key] for key in LINK_KEYS}
    twin = _same_item(db, product.created_by_id, product.knowledge_topic_id, link["shopee_item_id"])
    if twin is not None and twin.id != product.id:
        raise ApiError(409, "item_taken", f"Món trong link mới đã có trong nhóm: “{twin.name}”")
    for name, value in {**pending["fields"], **link}.items():
        setattr(product, name, value)
    product.pending_link = None
    _unapprove_if_failing(product)
    affiliate.ask_comment_refresh(db, [product.id], forget_links=True)


def sync(db: DbSession, connection: SheetConnection) -> None:
    """Read the connection's sheet and bring it in; what happened, or why not, is kept on it. Commits."""
    connection_id, sheet, tab = connection.id, connection.spreadsheet_id, connection.tab
    connection.tried_at, connection.requested_at = now(), None
    db.commit()
    error, rows, summary = None, [], {}
    try:
        rows, summary = parse(google_sheets.read(sheet, tab), tab)
    except SheetsError as err:
        error = err.message
        log.warning("Could not read the sheet of connection %s: %s %s", connection_id, err.message, err.detail)
    # The member may have disconnected, or pointed it at another sheet, while Google was read.
    connection = db.get(SheetConnection, connection_id, with_for_update=True, populate_existing=True)
    if connection is None or (connection.spreadsheet_id, connection.tab) != (sheet, tab):
        db.rollback()
        return
    topic = db.get(KnowledgeTopic, connection.knowledge_topic_id)
    if error is None and not can_add_products(topic, connection.owner_id):
        error = f"Chỉ người tạo nhóm “{topic.name}” mới thêm được sản phẩm vào nhóm này: chọn nhóm khác"
    connection.finished_at, connection.error = now(), error
    if error is None:
        counts = {"added": 0, "updated": 0, "unchanged": 0, "unapproved": 0}
        errors = list(summary["errors"])
        for row in rows:
            try:
                done, unapproved = _apply(db, connection, row)
            except RowError as err:
                errors.append({"row": row.number, "message": str(err)})
                continue
            counts[done] += 1
            counts["unapproved"] += unapproved
        errors.sort(key=lambda one: one["row"])
        connection.synced_at = connection.finished_at
        connection.result = counts | summary | {"errors": errors[:MAX_ERRORS], "error_count": len(errors)}
        log.info("Synced connection %s: %s", connection_id, counts)
    db.commit()


def busy(connection: SheetConnection) -> bool:
    """Asked for, or being read now."""
    if connection.requested_at is not None:
        return True
    began = connection.tried_at
    if began is None or now() - began > STALE_AFTER:
        return False
    return connection.finished_at is None or connection.finished_at < began


def due(db: DbSession) -> SheetConnection | None:
    """The next connection to read: one asked for first, else one not tried for EVERY."""
    return db.scalar(
        select(SheetConnection)
        .where(
            or_(
                SheetConnection.requested_at.is_not(None),
                SheetConnection.tried_at.is_(None),
                SheetConnection.tried_at <= now() - EVERY,
            )
        )
        .order_by(SheetConnection.requested_at.nulls_last(), SheetConnection.tried_at.nulls_first())
        .limit(1)
    )


def run_due(factory: sessionmaker) -> None:
    """Called by the worker between jobs: at most one sheet a round. Without a key nothing is tried."""
    try:
        with factory() as db:
            if not config.google_service_account_json():
                return
            connection = due(db)
            if connection is None:
                return
            sync(db, connection)
    except Exception:
        log.exception("Could not sync a product sheet")
