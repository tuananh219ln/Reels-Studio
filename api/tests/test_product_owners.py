"""A Page only takes the products of its owner's stock: refused when posting, queueing or attaching, left out of the
comments (product_owners.py, affiliate.may_carry; docs/decisions/2026-11-30-product-owner-per-page.md)."""

from datetime import UTC, datetime

import pytest
from conftest import login, make_user
from test_article_posts import add_article, add_product
from test_page_queue import MORNING, page, queue_item, rendered
from test_post_comments import add_post, attach

from reels_api import page_queue, post_comments
from reels_api.models import (
    AffCommentSetItem,
    ArticleAffiliateProduct,
    PageQueueItem,
    Publication,
    VideoAffiliateProduct,
)

PRODUCTS = "/api/affiliate-products"


@pytest.fixture
def me(db):
    return make_user(db)


@pytest.fixture
def binh(db):
    return make_user(db, email="binh@doi.vn", name="Trần Bình")


@pytest.fixture
def an(client, me):
    login(client)
    return client


def link(db, video, product) -> None:
    db.add(VideoAffiliateProduct(video_id=video.id, product_id=product.id))
    db.commit()


def assert_refused(response, product_name: str = "Gối của Bình") -> None:
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "product_owner_mismatch", response.text
    assert product_name in response.json()["message"] and "kho của Nguyễn Văn An" in response.json()["message"]


# Posting and queueing


def test_an_article_with_a_teammates_product_is_not_posted_until_it_is_swapped(an, db, me, binh):
    my_page = page(db, me)
    article = add_article(db, me)
    theirs, mine = add_product(db, binh, "Gối của Bình"), add_product(db, me, "Đệm")
    db.add(ArticleAffiliateProduct(article_id=article.id, product_id=theirs.id))
    db.commit()
    url = f"/api/articles/{article.id}"
    assert_refused(an.post(f"{url}/publish", json={"fanpage_id": my_page.id}))
    assert an.put(f"{url}/products", json={"product_ids": [mine.id]}).status_code == 200
    assert an.post(f"{url}/publish", json={"fanpage_id": my_page.id}).status_code == 200


def test_a_video_with_a_teammates_product_is_not_posted_unless_its_links_are_pasted_by_hand(an, db, me, binh, storage):
    my_page = page(db, me)
    video = rendered(db, storage, me)
    link(db, video, add_product(db, binh, "Gối của Bình"))
    publish = f"/api/videos/{video.id}/publish"
    assert_refused(an.post(publish, json={"fanpage_id": my_page.id}))
    video.manual_comment = True  # the app writes none of its comments: the products are only a record
    db.commit()
    assert an.post(publish, json={"fanpage_id": my_page.id}).status_code == 200


def test_the_queue_refuses_a_teammates_product_and_does_not_schedule_one_already_waiting(an, db, me, binh, storage):
    my_page = page(db, me)
    video = rendered(db, storage, me)
    link(db, video, add_product(db, binh, "Gối của Bình"))
    added = an.post("/api/queue", json={"video_id": video.id, "fanpage_id": my_page.id})
    assert added.status_code == 409 and "Gối của Bình" in added.json()["message"]
    # Queued before the rule: it waits, saying why.
    item = queue_item(db, my_page, video, me)
    assert page_queue.fill(db, MORNING) == 0
    db.refresh(item)
    assert "Gối của Bình" in item.error and db.get(PageQueueItem, item.id) is not None


# Attaching


def test_a_product_must_fit_the_pages_a_video_is_posted_or_queued_on(an, db, me, binh, storage):
    their_page = page(db, binh, "Trang của Bình", page_id="222")
    queued, posted, free = (rendered(db, storage, me) for _ in range(3))
    queue_item(db, their_page, queued, binh)
    db.add(
        Publication(
            video_id=posted.id,
            platform="facebook",
            fanpage_id=their_page.id,
            status="published",
            published_at=datetime.now(UTC),
            created_by_id=binh.id,
        )
    )
    db.commit()
    mine, theirs = add_product(db, me, "Đệm của An"), add_product(db, binh, "Gối của Bình")
    for video in (queued, posted):
        refused = an.put(f"{PRODUCTS}/videos/{video.id}", json={"product_ids": [mine.id]})
        assert refused.json()["code"] == "product_owner_mismatch", refused.text
        assert an.put(f"{PRODUCTS}/videos/{video.id}", json={"product_ids": [theirs.id]}).status_code == 200
    # On no Page yet: anything attaches, and posting is where it is refused.
    both = {"product_ids": [mine.id, theirs.id]}
    assert an.put(f"{PRODUCTS}/videos/{free.id}", json=both).status_code == 200


def test_the_article_picker_offers_only_my_own_products(an, db, me, binh):
    article = add_article(db, me)
    add_product(db, binh, "Gối của Bình")
    add_product(db, me, "Đệm")
    choices = an.get(f"/api/articles/{article.id}/product-choices").json()
    assert [row["name"] for row in choices] == ["Đệm"]


# The comments


def test_a_new_comment_leaves_a_teammates_link_out(db, me, binh, storage, fakes):
    post = add_post(db, storage, me, fakes)
    attach(db, post, "Nồi hầm mini")
    theirs = attach(db, post, "Gối cao su của Bình")
    theirs.created_by_id = binh.id
    db.commit()
    post_comments.write(db, post)
    db.refresh(post)
    assert "Nồi hầm mini: " in post.comment_text and "Bình" not in post.comment_text


def test_the_same_item_added_by_both_goes_in_once_with_the_owners_link(db, me, binh, storage, fakes):
    post = add_post(db, storage, me, fakes)
    mine = attach(db, post, "Nồi hầm mini")
    twin = attach(db, post, "Nồi hầm mini")
    twin.created_by_id, twin.url = binh.id, "https://s.shopee.vn/cua-binh"
    db.commit()
    for _ in range(2):  # written, then edited
        post.comment_requested_at = datetime.now(UTC)
        db.commit()
        post_comments.write(db, post)
        db.refresh(post)
    assert mine.url in post.comment_text and twin.url not in post.comment_text


@pytest.mark.parametrize("new_link", [None, "https://s.shopee.vn/moi"])
def test_a_comment_already_up_keeps_a_teammates_link(db, me, binh, storage, fakes, new_link):
    post = add_post(db, storage, me, fakes)
    product = attach(db, post, "Gối cao su của Bình")
    post_comments.write(db, post)
    db.refresh(post)
    # The comment went up before the rule: the product is a teammate's, and its link may since have changed.
    product.created_by_id, product.url = binh.id, new_link or product.url
    post.comment_requested_at = datetime.now(UTC)
    db.commit()
    post_comments.write(db, post)
    db.refresh(post)
    assert f"Gối cao su của Bình: {product.url}" in post.comment_text


# Comment sets


def test_a_set_takes_no_new_product_of_a_teammate_and_generates_from_the_owners(an, db, me, binh):
    my_page = page(db, me)
    mine = [add_product(db, me, name) for name in ("Gối", "Đệm mát", "Chăn lông")]
    theirs = add_product(db, binh, "Gối của Bình")
    body = {"fanpage_id": my_page.id, "name": "Bộ 01", "product_ids": [one.id for one in mine] + [theirs.id]}
    assert_refused(an.post("/api/aff-sets", json=body))
    preview = an.post(
        "/api/aff-sets/generate", json={"fanpage_id": my_page.id, "split": "random", "per_set": 10}
    ).json()
    assert [len(one["products"]) for one in preview["sets"]] == [3]
    listed = {row["id"]: row["usable"] for row in an.get(f"/api/aff-sets?fanpage_id={my_page.id}").json()["products"]}
    assert listed[theirs.id] is False and all(listed[one.id] for one in mine)


def test_a_set_holding_a_teammates_product_from_before_is_still_edited(an, db, me, binh):
    my_page = page(db, me)
    old, mine = add_product(db, binh, "Gối của Bình"), add_product(db, me, "Đệm mát")
    made = an.post("/api/aff-sets", json={"fanpage_id": my_page.id, "name": "Bộ 01", "product_ids": [mine.id]}).json()
    db.add(AffCommentSetItem(set_id=made["id"], product_id=old.id, position=2))
    db.commit()
    db.expire_all()
    saved = an.put(f"/api/aff-sets/{made['id']}", json={"name": "Bộ mới", "product_ids": [old.id, mine.id]})
    assert saved.status_code == 200, saved.text
    assert [row["usable"] for row in saved.json()["products"]] == [False, True]


# What already breaks the rule


def test_the_mismatch_list_names_waiting_and_live_posts_and_skips_hand_pasted_ones(an, db, me, binh, storage, fakes):
    live = add_post(db, storage, me, fakes)
    theirs = attach(db, live, "Gối cao su của Bình")
    theirs.created_by_id = binh.id
    live.comment_text = f"{theirs.name}: {theirs.url}"
    my_page = page(db, me, "Trang Hai", page_id="999")
    waiting, by_hand = rendered(db, storage, me), rendered(db, storage, me)
    by_hand.manual_comment = True
    for video in (waiting, by_hand):
        link(db, video, theirs)
        queue_item(db, my_page, video, me, position=video.id)
    article = add_article(db, me)
    db.add(ArticleAffiliateProduct(article_id=article.id, product_id=theirs.id))
    db.add(
        Publication(
            article_id=article.id, platform="facebook", fanpage_id=my_page.id, status="pending", created_by_id=me.id
        )
    )
    db.commit()

    rows = an.get(f"{PRODUCTS}/owner-mismatches").json()
    found = {(row["kind"], row["id"]): row for row in rows}
    assert set(found) == {("video", live.video_id), ("video", waiting.id), ("article", article.id)}
    assert [row["state"] for row in rows] == ["waiting", "waiting", "published"]
    assert found["video", live.video_id]["products"] == [
        {"name": theirs.name, "created_by": "Trần Bình", "in_comment": True}
    ]
    assert found["video", waiting.id]["products"][0]["in_comment"] is False
    assert found["video", waiting.id]["owner_name"] == "Nguyễn Văn An"
