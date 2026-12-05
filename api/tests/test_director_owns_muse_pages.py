"""A muse's Page carries the director's stock and accounts, and the director acts on it as its owner
(docs/decisions/2026-12-02-director-owns-muse-pages.md)."""

import pytest
from conftest import client_for, login, make_user, make_video
from test_article_posts import add_product
from test_departments import URL, boss, director, make_department, new_muse, page  # noqa: F401  (fixtures)
from test_telegram import bot, link, texts  # noqa: F401  (bot is a fixture)

from reels_api import affiliate, ownership, post_links, product_owners, stock_owner, telegram
from reels_api.errors import ApiError
from reels_api.models import AffiliateAccount, Fanpage, PageQueueItem, User, VideoAffiliateProduct


def test_a_muses_page_and_product_count_as_the_directors(boss, db, director):
    department = make_department(boss)
    muse = db.get(User, new_muse(boss, department["id"]))
    stranger = make_user(db, email="ngoai@doi.vn", name="Người Ngoài")
    row = page(db, "701", "Page của muse", owner=muse)
    assert stock_owner.of_page(row) == director.id
    assert affiliate.of_owner(add_product(db, director, "Của giám đốc"), row)
    assert affiliate.of_owner(add_product(db, muse, "Của muse"), row)
    assert not affiliate.of_owner(add_product(db, stranger, "Của người ngoài"), row)
    # Outside a department nothing changes: a Page takes only its own owner's stock.
    loose = page(db, "702", "Page của người ngoài", owner=stranger)
    assert stock_owner.of_page(loose) == stranger.id
    assert not affiliate.of_owner(add_product(db, director, "Của giám đốc 2"), loose)


def test_the_director_acts_as_owner_of_a_muses_page_but_a_stranger_does_not(boss, db, director):
    department = make_department(boss)
    muse = db.get(User, new_muse(boss, department["id"]))
    other = db.get(User, new_muse(boss, department["id"], 2))
    row = page(db, "703", "Page của muse", owner=muse)
    ownership.ensure_page_owner(row, director.id)
    ownership.ensure_page_owner(row, muse.id)
    with pytest.raises(ApiError):
        ownership.ensure_page_owner(row, other.id)
    outside = page(db, "704", "Page ngoài phòng", owner=make_user(db, email="ngoai@doi.vn", name="Người Ngoài"))
    with pytest.raises(ApiError):
        ownership.ensure_page_owner(outside, director.id)


def test_the_mismatch_list_does_not_name_the_directors_product_on_a_muses_page(boss, db, director, storage):
    department = make_department(boss)
    muse = db.get(User, new_muse(boss, department["id"]))
    stranger = make_user(db, email="ngoai@doi.vn", name="Người Ngoài")
    row = page(db, "705", "Page của muse", owner=muse)
    video = make_video(db, storage, muse, scene_count=1)
    db.add_all(
        [
            VideoAffiliateProduct(video_id=video.id, product_id=add_product(db, director, "Của giám đốc").id),
            PageQueueItem(fanpage_id=row.id, video_id=video.id, position=1, added_by_id=muse.id),
        ]
    )
    db.commit()
    assert product_owners.mismatches(db) == []
    db.add(VideoAffiliateProduct(video_id=video.id, product_id=add_product(db, stranger, "Của người ngoài").id))
    db.commit()
    assert [p["name"] for row in product_owners.mismatches(db) for p in row["products"]] == ["Của người ngoài"]


def test_the_director_sets_the_shopee_account_of_a_muses_page_and_a_stranger_cannot(app, boss, db, director):
    department = make_department(boss)
    muse = db.get(User, new_muse(boss, department["id"]))
    row = page(db, "706", "Page của muse", owner=muse)
    account = AffiliateAccount(platform="shopee", owner_id=director.id, name="Shopee GĐ")
    db.add(account)
    db.commit()
    done = boss.put(f"/api/fanpages/{row.id}/shopee-account", json={"account_id": account.id})
    assert done.status_code == 200, done.json()
    assert db.get(Fanpage, row.id).shopee_account_id == account.id
    make_user(db, email="ngoai@doi.vn", name="Người Ngoài")
    stranger = client_for(app)
    login(stranger, "ngoai@doi.vn")
    refused = stranger.put(f"/api/fanpages/{row.id}/shopee-account", json={"account_id": None})
    assert refused.status_code == 403


def test_a_page_given_back_and_forth_keeps_the_directors_accounts(boss, db, director):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    row = page(db, "707", "Page của giám đốc", owner=director)
    account = AffiliateAccount(platform="shopee", owner_id=director.id, name="Shopee GĐ")
    db.add(account)
    db.commit()
    row.shopee_account_id = account.id
    db.commit()
    assert boss.post(f"{URL}/{department['id']}/members/{member}/pages", json={"fanpage_id": row.id}).status_code == 200
    assert boss.delete(f"{URL}/{department['id']}/members/{member}/pages/{row.id}").status_code == 200
    db.refresh(row)
    assert (row.owner_id, row.shopee_account_id) == (director.id, account.id)


def test_a_muses_broken_page_is_told_to_the_director_not_to_the_muse(boss, db, director, bot, storage):
    department = make_department(boss)
    muse = db.get(User, new_muse(boss, department["id"]))
    link(db, director)
    link(db, muse, chat=7002)
    row = page(db, "708", "Page của muse", owner=muse)
    row.check_error = "Token hết hạn"
    db.commit()
    assert telegram.collect(db) == 1
    telegram.deliver(db, storage)
    sent = bot.telegram_sent("sendMessage")
    assert len(sent) == 1 and sent[0]["chat_id"] == 7001 and "Page của muse mất kết nối" in sent[0]["text"]


def test_my_pages_for_posting_include_a_muses_page_for_the_director_only(boss, db, director):
    department = make_department(boss)
    muse = db.get(User, new_muse(boss, department["id"]))
    own = page(db, "709", "Page của giám đốc", owner=director)
    given = page(db, "710", "Page của muse", owner=muse)
    stranger = make_user(db, email="ngoai@doi.vn", name="Người Ngoài")
    page(db, "711", "Page của người ngoài", owner=stranger)
    assert {row.id for row in post_links.my_pages(db, director.id)} == {own.id, given.id}
    assert {row.id for row in post_links.my_pages(db, muse.id)} == {given.id}
    assert {row.id for row in post_links.my_pages(db, stranger.id)} == {
        row.id for row in db.query(Fanpage).filter_by(owner_id=stranger.id)
    }
