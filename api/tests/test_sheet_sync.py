"""Products read from a member's Google Sheet (sheet_sync.py, "Đồng bộ sheet"), against the fake Google."""

import io
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta

import pytest
from conftest import client_for, first_topic, login, make_user, make_video
from fake_services import SHEET_ROBOT
from openpyxl import load_workbook
from sqlalchemy import select
from test_affiliate_group_owner import group
from test_page_queue import page

from reels_api import sheet_sync
from reels_api.models import AffiliateProduct, Publication, SheetConnection, VideoAffiliateProduct

URL = "/api/sheet-sync"
PRODUCTS = "/api/affiliate-products"
SHEET = "1AbCdEfGhIjKlMnOpQrStUvWxYz012345"
HEADER = [
    "STT", "Sub_id1", "Sub_id2", "Tên sản phẩm", "Link gốc", "Link affiliate", "Giá niêm yết", "% hoa hồng",
    "Hoa hồng/đơn (đ)", "Đã bán", "Rating", "Shop", "Ghi chú", "% Xtra", "Link ảnh", "Hook", "Lợi ích 1",
    "Lợi ích 2",
]  # fmt: skip


@pytest.fixture
def me(db):
    return make_user(db)


@pytest.fixture
def an(client, me, fakes):
    login(client)
    return client


def line(code: str = "caylau01", item: int = 111, link: str = "https://s.shopee.vn/an1", **cells) -> list:
    """One row as the sheet gives it: numbers held as numbers, shown the Vietnamese way."""
    values = {
        "STT": "1",
        "Sub_id1": "giadung",
        "Sub_id2": code,
        "Tên sản phẩm": f"Cây lau {code}",
        "Link gốc": f"https://shopee.vn/product/7/{item}",
        "Link affiliate": link,
        "Giá niêm yết": (179000, "179.000"),
        "% hoa hồng": (0.1, "10,0%"),
        "Hoa hồng/đơn (đ)": (17900, "17.900"),
        "Đã bán": (200000, "200000"),
        "Rating": (4.9, "4,9"),
        "Shop": "Kitimop Official Store (Mall)",
    } | cells
    return [values.get(name, "") for name in HEADER]


def write_sheet(fakes, *rows: list, sheet: str = SHEET) -> None:
    fakes.sheets[sheet] = {"TONG_HOP": [HEADER, *rows]}


def connect(client, db, topic_id: int | None = None, sheet: str = SHEET):
    body = {
        "link": f"https://docs.google.com/spreadsheets/d/{sheet}/edit#gid=0",
        "knowledge_topic_id": topic_id or first_topic(db).id,
    }
    return client.put(URL, json=body)


def run_sync(db) -> SheetConnection:
    db.expire_all()
    connection = db.scalar(select(SheetConnection).order_by(SheetConnection.id))
    sheet_sync.sync(db, connection)
    db.expire_all()
    return db.get(SheetConnection, connection.id)


def products(db) -> dict[str, AffiliateProduct]:
    db.expire_all()
    return {row.sub_id2: row for row in db.scalars(select(AffiliateProduct))}


def approve(client, db, code: str) -> None:
    answer = client.post(f"{PRODUCTS}/{products(db)[code].id}/approve")
    assert answer.status_code == 200, answer.text


# Reading


def test_rows_become_my_drafts_with_the_sheets_figures_and_words(an, db, me, fakes):
    write_sheet(
        fakes,
        line(**{"% Xtra": (0.05, "5%"), "Ghi chú": "TREO chờ hàng", "Hook": "Lau không còng lưng"}),
        line(
            "chasan01", 222, "https://s.shopee.vn/an2", **{"Lợi ích 1": "Xoay 180°", "Link ảnh": "https://x.vn/a.jpg"}
        ),
        line("chuaco01", 333, ""),  # no affiliate link yet
        line("saigia01", 444, "https://s.shopee.vn/an4", **{"Giá niêm yết": "liên hệ"}),
        ["", "", "", "", "", "", "", "", (0, "0")],  # a formula dragged down
    )
    assert connect(an, db).status_code == 200
    connection = run_sync(db)

    assert connection.error is None
    assert (connection.result["added"], connection.result["no_link"], connection.result["error_count"]) == (2, 1, 1)
    assert connection.result["errors"] == [{"row": 5, "message": "Giá niêm yết không đọc được"}]
    rows = products(db)
    first = rows["caylau01"]
    assert (first.created_by_id, first.status, first.platform) == (me.id, "draft", "shopee")
    assert (first.price, first.commission_rate, first.xtra_rate, first.rating, first.sold) == (
        179000,
        10,
        5,
        4.9,
        200000,
    )
    assert (first.shop_name, first.shop_type, first.shopee_item_id) == ("Kitimop Official Store", "mall", 111)
    assert (first.sub_id1, first.hook, first.note) == ("giadung", "Lau không còng lưng", "TREO chờ hàng")
    assert (rows["chasan01"].benefits, rows["chasan01"].image_url) == (["Xoay 180°"], "https://x.vn/a.jpg")
    listed = {row["sub_id2"]: row["paused"] for row in an.get(PRODUCTS).json()}
    assert listed == {"caylau01": True, "chasan01": False}


def test_the_bottom_row_of_a_code_counts_and_a_row_taken_out_changes_nothing(an, db, fakes):
    write_sheet(fakes, line(), line(**{"Giá niêm yết": (99000, "99.000")}))
    connect(an, db)
    assert run_sync(db).result["replaced"] == 1
    assert products(db)["caylau01"].price == 99000
    write_sheet(fakes, line("khac01", 999, "https://s.shopee.vn/khac"))
    run_sync(db)
    assert set(products(db)) == {"caylau01", "khac01"}


def test_a_product_listed_before_takes_the_code_instead_of_being_added_again(an, db, me, fakes):
    old = AffiliateProduct(
        knowledge_topic_id=first_topic(db).id,
        name="Cây lau cũ",
        url="https://s.shopee.vn/an1",
        page_url="https://shopee.vn/product/7/111",
        shopee_item_id=111,
        shop_name="Shop",
        shop_type="mall",
        rating=4.9,
        sold=1000,
        price=100000,
        commission_rate=8,
        status="approved",
        created_by_id=me.id,
    )
    db.add(old)
    db.commit()
    write_sheet(fakes, line())
    connect(an, db)
    result = run_sync(db).result
    assert (result["added"], result["updated"]) == (0, 1)
    (only,) = products(db).values()
    assert (only.id, only.sub_id2, only.price, only.status) == (old.id, "caylau01", 179000, "approved")


def test_new_figures_keep_the_approval_until_the_product_fails_the_rules(an, db, fakes):
    write_sheet(fakes, line())
    connect(an, db)
    run_sync(db)
    approve(an, db, "caylau01")
    write_sheet(fakes, line(**{"Giá niêm yết": (150000, "150.000")}))
    assert run_sync(db).result["unapproved"] == 0
    assert (products(db)["caylau01"].price, products(db)["caylau01"].status) == (150000, "approved")
    write_sheet(fakes, line(**{"Rating": (4.2, "4,2")}))
    assert run_sync(db).result["unapproved"] == 1
    assert products(db)["caylau01"].status == "draft"
    assert run_sync(db).result["unchanged"] == 1


# A changed link waits for its owner


def live_reel(db, storage, me, product) -> Publication:
    video = make_video(db, storage, me, scene_count=1)
    db.add(VideoAffiliateProduct(video_id=video.id, product_id=product.id))
    post = Publication(
        video_id=video.id,
        platform="facebook",
        status="published",
        published_at=datetime.now(UTC),
        comment_id="c-1",
        created_by_id=me.id,
    )
    db.add(post)
    db.commit()
    return post


def test_a_new_link_waits_and_only_taking_it_edits_the_comments(an, db, me, storage, fakes):
    write_sheet(fakes, line())
    connect(an, db)
    run_sync(db)
    approve(an, db, "caylau01")
    post = live_reel(db, storage, me, products(db)["caylau01"])
    write_sheet(fakes, line(link="https://s.shopee.vn/moi", **{"Giá niêm yết": (150000, "150.000")}))
    run_sync(db)

    product = products(db)["caylau01"]
    # The figures follow at once; the link, and so the comment, do not.
    assert (product.url, product.price) == ("https://s.shopee.vn/an1", 150000)
    db.refresh(post)
    assert post.comment_requested_at is None
    (waiting,) = an.get(URL).json()["waiting"]
    assert (waiting["current_url"], waiting["new_url"], waiting["new_name"]) == (
        "https://s.shopee.vn/an1",
        "https://s.shopee.vn/moi",
        None,
    )

    taken = an.post(f"{URL}/links", json={"product_ids": [product.id], "accept": True})
    assert taken.status_code == 200 and taken.json()["waiting"] == [], taken.text
    assert products(db)["caylau01"].url == "https://s.shopee.vn/moi"
    db.refresh(post)
    assert post.comment_requested_at is not None


def test_a_link_kept_stays_kept_until_the_sheet_gives_another(an, db, fakes):
    write_sheet(fakes, line())
    connect(an, db)
    run_sync(db)
    write_sheet(fakes, line(link="https://s.shopee.vn/moi"))
    run_sync(db)
    product_id = products(db)["caylau01"].id
    an.post(f"{URL}/links", json={"product_ids": [product_id], "accept": False})
    run_sync(db)
    assert an.get(URL).json()["waiting"] == []
    write_sheet(fakes, line(link="https://s.shopee.vn/moi-nua"))
    run_sync(db)
    assert [one["new_url"] for one in an.get(URL).json()["waiting"]] == ["https://s.shopee.vn/moi-nua"]
    write_sheet(fakes, line())  # back to the saved link: nothing to decide
    run_sync(db)
    assert an.get(URL).json()["waiting"] == [] and products(db)["caylau01"].pending_link is None


def test_another_item_under_the_same_code_waits_with_its_whole_row(an, db, fakes):
    write_sheet(fakes, line())
    connect(an, db)
    run_sync(db)
    write_sheet(fakes, line(item=555, link="https://s.shopee.vn/shop-khac", **{"Tên sản phẩm": "Cây lau shop khác"}))
    run_sync(db)
    product = products(db)["caylau01"]
    assert (product.name, product.shopee_item_id) == ("Cây lau caylau01", 111)
    (waiting,) = an.get(URL).json()["waiting"]
    assert waiting["new_name"] == "Cây lau shop khác"
    an.post(f"{URL}/links", json={"product_ids": [product.id], "accept": True})
    product = products(db)["caylau01"]
    assert (product.name, product.shopee_item_id, product.url) == (
        "Cây lau shop khác",
        555,
        "https://s.shopee.vn/shop-khac",
    )


# Whose sheet, and when it is read


def test_a_sheet_is_one_members_and_goes_into_a_group_of_theirs(an, app, db, me, fakes):
    binh = make_user(db, email="binh@doi.vn", name="Trần Bình")
    theirs = group(db, binh, "Nhóm của Bình")
    assert connect(an, db, theirs.id).status_code == 403
    assert connect(an, db).status_code == 200
    other = client_for(app)
    login(other, "binh@doi.vn")
    taken = connect(other, db, theirs.id)
    assert (taken.status_code, taken.json()["code"]) == (409, "sheet_taken")
    assert other.get(URL).json()["connection"] is None
    assert an.put(URL, json={"link": "https://vidu.vn", "knowledge_topic_id": first_topic(db).id}).status_code == 422


def test_an_unshared_sheet_says_whom_to_share_it_with(an, db, fakes):
    write_sheet(fakes, line())
    fakes.sheets_unshared.add(SHEET)
    status = connect(an, db).json()
    assert (status["configured"], status["email"]) == (True, SHEET_ROBOT)
    assert status["connection"]["busy"] is True
    connection = run_sync(db)
    assert SHEET_ROBOT in connection.error and connection.synced_at is None and products(db) == {}
    assert an.get(URL).json()["connection"]["busy"] is False


def test_a_tab_without_the_columns_is_refused_by_name(an, db, fakes):
    fakes.sheets[SHEET] = {"TONG_HOP": [["Sub_id2", "Tên sản phẩm"], ["a01", "A"]]}
    connect(an, db)
    assert "thiếu cột: Link gốc, Link affiliate" in run_sync(db).error


def test_the_worker_reads_when_asked_and_then_every_half_hour(an, db, fakes, monkeypatch):
    write_sheet(fakes, line())
    connect(an, db)

    def factory():
        return nullcontext(db)  # the test's session, rolled back after it

    key = fakes.env()["GOOGLE_SERVICE_ACCOUNT_JSON"]
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON", "")
    sheet_sync.run_due(factory)  # no key: nothing is tried
    assert products(db) == {}
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON", key)
    sheet_sync.run_due(factory)
    assert set(products(db)) == {"caylau01"}
    assert sheet_sync.due(db) is None
    connection = db.scalar(select(SheetConnection))
    connection.tried_at -= timedelta(minutes=31)
    db.commit()
    assert sheet_sync.due(db) is not None


def test_disconnecting_keeps_the_products_and_forgets_the_waiting_links(an, db, fakes):
    write_sheet(fakes, line())
    connect(an, db)
    run_sync(db)
    write_sheet(fakes, line(link="https://s.shopee.vn/moi"))
    run_sync(db)
    status = an.delete(URL).json()
    assert status["connection"] is None and status["waiting"] == []
    assert products(db)["caylau01"].pending_link is None


def test_the_custom_link_file_carries_the_sheets_codes_and_the_page_third(an, db, me, fakes):
    my_page = page(db, me)
    write_sheet(fakes, line())
    connect(an, db)
    run_sync(db)
    approve(an, db, "caylau01")
    query = f"topic_id={first_topic(db).id}&include_linked=true"
    answer = an.get(f"{PRODUCTS}/custom-link/export.xlsx?{query}")
    assert answer.status_code == 200, answer.text
    sheet = load_workbook(io.BytesIO(answer.content)).worksheets[0]
    assert [cell.value for cell in sheet[2]][:4] == [
        "https://shopee.vn/product/7/111",
        "giadung",
        "caylau01",
        f"p{my_page.id}",
    ]


def test_without_a_key_the_screen_says_so(client, db, me):
    login(client)
    status = client.get(URL).json()
    assert (status["configured"], status["email"], status["problem"]) == (False, None, None)
