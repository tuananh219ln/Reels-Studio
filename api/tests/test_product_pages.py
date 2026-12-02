"""Affiliate › Sản phẩm a page at a time: the pages, the figures over the tabs, the orders, and approving or deleting
everything the filters match."""

import pytest
from conftest import first_topic, make_user
from test_affiliate import URL, add, add_approved, an, me  # noqa: F401 fixtures

from reels_api.models import AffiliateProduct

PAGE = f"{URL}/page"


def seed(db, user, count: int, **fields) -> list[AffiliateProduct]:
    """`count` rows with the same money per order, so only the last key of an order tells them apart."""
    values = {
        "shop_name": "Shop",
        "shop_type": "mall",
        "rating": 4.9,
        "sold": 500,
        "price": 100_000,
        "commission_rate": 10,
        **fields,
    }
    rows = [
        AffiliateProduct(knowledge_topic_id=first_topic(db).id, name=f"Món {number}", created_by_id=user.id, **values)
        for number in range(count)
    ]
    db.add_all(rows)
    db.commit()
    return rows


def read(an, **params) -> dict:
    answer = an.get(PAGE, params=params)
    assert answer.status_code == 200, answer.text
    return answer.json()


@pytest.mark.parametrize(
    "sort", ["commission_desc", "commission_asc", "sold_desc", "rating_desc", "created_desc", "updated_desc"]
)
def test_the_pages_hold_every_product_once(an, db, me, sort):  # noqa: F811
    rows = seed(db, me, 47)
    first = read(an, sort=sort)
    assert (first["page"], first["page_size"], first["total"], len(first["items"])) == (1, 20, 47, 20)
    seen = [row["id"] for page in (1, 2, 3) for row in read(an, sort=sort, page=page)["items"]]
    assert sorted(seen) == sorted(row.id for row in rows)
    # Past the end reads the last page, as after deleting what was on it.
    assert (read(an, sort=sort, page=9)["page"], len(read(an, sort=sort, page=9)["items"])) == (3, 7)


@pytest.mark.parametrize("size", [5, 10, 50, 100])
def test_a_member_picks_how_many_rows_a_page_shows(an, db, me, size):  # noqa: F811
    seed(db, me, 12)
    page = read(an, page_size=size)
    assert (page["page_size"], len(page["items"]), page["total"]) == (size, min(size, 12), 12)


@pytest.mark.parametrize("params", [{"page_size": 30}, {"page": 0}, {"sort": "name"}, {"status": "draft"}])
def test_an_unknown_page_size_page_order_or_tab_is_refused(an, params):  # noqa: F811
    assert an.get(PAGE, params=params).status_code == 422


def test_the_orders(an, db):  # noqa: F811
    cheap = add(an, db, name="Rẻ", price=10_000, sold=900, rating=4.7)
    dear = add(an, db, name="Đắt", price=300_000, sold=200, rating=5)

    def names(sort: str) -> list[int]:
        return [row["id"] for row in read(an, sort=sort)["items"]]

    assert names("commission_desc") == [dear["id"], cheap["id"]]
    assert names("commission_asc") == [cheap["id"], dear["id"]]
    assert names("sold_desc") == [cheap["id"], dear["id"]]
    assert names("rating_desc") == [dear["id"], cheap["id"]]
    assert names("created_desc") == [dear["id"], cheap["id"]]


def test_the_tabs_are_counted_on_every_match_and_not_on_the_open_one(an, db, me):  # noqa: F811
    seed(db, me, 21)  # drafts ready to approve, no link
    seed(db, me, 3, rating=0, sold=0)  # nobody filled in their figures
    seed(db, me, 2, status="approved", url="https://s.shopee.vn/a")
    seed(db, me, 1, status="approved")  # approved, no link yet
    page = read(an, status="approved")
    assert page["counts"] == {"all": 27, "need_info": 3, "pending": 21, "approved": 3, "no_link": 25}
    assert (page["total"], page["ready_for_comments"], page["waiting_link"]) == (3, 2, 1)
    assert read(an, status="need_info")["total"] == 3
    assert read(an, status="approved", no_link=True)["total"] == 1


def test_my_stock_is_shown_first_and_a_teammates_may_be_chosen(an, db, me):  # noqa: F811
    other = make_user(db, email="binh@doi.vn", name="Trần Bình")
    seed(db, other, 2, sub_id1="bep")
    assert (read(an)["owner"], read(an)["total"]) == ("all", 2)
    seed(db, me, 1, sub_id1="giadung")
    page = read(an)
    assert (page["owner"], page["total"], page["categories"]) == (me.id, 1, ["bep", "giadung"])
    assert {(one["id"], one["count"]) for one in page["owners"]} == {(me.id, 1), (other.id, 2)}
    assert read(an, owner="all")["total"] == 3
    assert read(an, owner=other.id)["total"] == 2
    assert read(an, owner="all", category="bep")["total"] == 2
    assert an.get(PAGE, params={"owner": "x"}).status_code == 422


def test_approving_everything_that_matches_with_a_link(an, db, me):  # noqa: F811
    linked = seed(db, me, 23, url="https://s.shopee.vn/a")
    bare = seed(db, me, 2)
    low = seed(db, me, 1, url="https://s.shopee.vn/b", rating=4.2)
    assert read(an)["approvable_with_link"] == 23
    answer = an.post(f"{URL}/approve", json={"filter": {"owner": me.id, "has_link": True}})
    assert answer.json() == {"approved": 23, "skipped": 1}
    db.expire_all()
    assert {row.status for row in linked} == {"approved"}
    assert {row.status for row in [*bare, *low]} == {"draft"}


def test_deleting_everything_that_matches_takes_the_number_the_member_saw(an, db, me):  # noqa: F811
    seed(db, me, 25)
    body = {"filter": {"owner": "all"}}
    assert an.post(f"{URL}/delete", json=body).status_code == 422
    stale = an.post(f"{URL}/delete", json={**body, "expected": 24})
    assert (stale.status_code, stale.json()["code"]) == (409, "list_changed")
    assert read(an)["total"] == 25
    assert an.post(f"{URL}/delete", json={**body, "expected": 25}).json() == {"deleted": 25, "skipped": 0}
    assert read(an)["total"] == 0


@pytest.mark.parametrize("by_filter", [False, True])
def test_several_deleted_at_once_leave_a_teammates_products(an, db, me, by_filter):  # noqa: F811
    other = make_user(db, email="binh@doi.vn", name="Trần Bình")
    theirs = seed(db, other, 2)
    mine = add_approved(an, db)
    body = (
        {"filter": {"owner": "all"}, "expected": 3}
        if by_filter
        else {"product_ids": [mine["id"], *(row.id for row in theirs)]}
    )
    assert an.post(f"{URL}/delete", json=body).json() == {"deleted": 1, "skipped": 2}
    assert [row["id"] for row in an.get(URL).json()] == sorted((row.id for row in theirs), reverse=True)
