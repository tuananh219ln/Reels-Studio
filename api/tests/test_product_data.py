"""Clean product figures and shop names: how a price is read, and a sheet's "Shop" cell split into the shop's name, its
type and the member's remark."""

import pytest
from test_sheet_sync import PRODUCTS, an, connect, line, me, products, run_sync, write_sheet  # noqa: F401 fixtures

from reels_api import affiliate, sheet_sync


@pytest.mark.parametrize(
    ("cell", "money"),
    [
        ("120.000", 120_000),
        ("120,000", 120_000),
        ("1,234,000", 1_234_000),
        ("1.234.000đ", 1_234_000),
        ("120k", 120_000),
        ("45,0k", 45_000),
        ("1,2tr", 1_200_000),
        ("₫900", 900),
        ("93247", 93_247),
        ("108001", 108_001),  # an odd price is the shop's own: it is kept as written
        ("liên hệ", None),
    ],
)
def test_a_price_is_read_however_its_thousands_are_grouped(cell, money):
    assert affiliate.money(cell) == money


@pytest.mark.parametrize(
    ("cell", "name", "kind", "remark"),
    [
        ("Kitimop Official Store (Mall)", "Kitimop Official Store", "mall", ""),
        ("Nhà Vừng (Yêu thích+)", "Nhà Vừng", "preferred_plus", ""),
        ("Nhà Vừng (Shop thường)", "Nhà Vừng", "other", ""),
        (
            "GIẤY POSY (Mall) — giá dao động 136-147k, lấy trung bình",
            "GIẤY POSY",
            "mall",
            "giá dao động 136-147k, lấy trung bình",
        ),
        ("Home (chưa xác định Mall)", "Home", "unknown", "chưa xác định Mall"),
        ("Seaways VN", "Seaways VN", "unknown", ""),
        ("Inochi Việt Nam Mall", "Inochi Việt Nam Mall", "unknown", ""),
        # A bracket that says nothing about the type is part of the name, and so is a hyphen.
        ("Gia dụng (Hà Nội) - kho 2", "Gia dụng (Hà Nội) - kho 2", "unknown", ""),
        ("(Mall)", "(Mall)", "mall", ""),
    ],
)
def test_a_shop_cell_is_split_into_name_type_and_remark(cell, name, kind, remark):
    assert sheet_sync.split_shop(cell) == (name, kind, remark)


def test_a_remark_in_the_shop_cell_goes_to_the_note_and_a_second_sync_changes_nothing(an, db, fakes):  # noqa: F811
    write_sheet(
        fakes,
        line(**{"Shop": "GIẤY POSY (Mall) — giá dao động 136-147k", "Ghi chú": "Hàng mới"}),
        line("khongro01", 222, "https://s.shopee.vn/an2", **{"Shop": "Inochi Việt Nam Mall"}),
    )
    connect(an, db)
    run_sync(db)

    rows = products(db)
    first = rows["caylau01"]
    assert (first.shop_name, first.shop_type, first.note) == ("GIẤY POSY", "mall", "Hàng mới · giá dao động 136-147k")
    listed = {row["sub_id2"]: row for row in an.get(PRODUCTS).json()}
    assert listed["khongro01"]["shop_type_label"] == "Chưa rõ loại shop"
    # The name says Mall, the type does not: asked to be looked at, never changed by the app.
    assert (listed["khongro01"]["shop_review"], listed["caylau01"]["shop_review"]) == (True, False)
    assert [row["source"] for row in listed.values()] == ["sheet", "sheet"]

    again = run_sync(db).result
    assert (again["added"], again["updated"], again["unchanged"]) == (0, 0, 2)
