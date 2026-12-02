"""Content made from affiliate products (product_content.py): what each product already has, which are next, "Tạo
bài ảnh" on a product, and the assistant's tools for it."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from conftest import login, make_user, make_video, photo_bytes
from sqlalchemy import select
from test_article_posts import add_product
from test_mcp import call, grant, mcp_client, payload  # noqa: F401
from test_page_queue import page, queue_item

from reels_api import article_posts, remote_media, routes_articles
from reels_api.models import Article, ArticleAffiliateProduct, Publication, VideoAffiliateProduct

PRODUCTS = "/api/affiliate-products"
FROM_PRODUCT = "/api/articles/from-product"
WORDS = {"hook": "Lau nhà không còng lưng", "benefits": ["Tự vắt", "Xoay 360°", "Sàn khô nhanh"]}


@pytest.fixture
def me(db):
    return make_user(db)


@pytest.fixture
def an(client, me):
    login(client)
    return client


@pytest.fixture
def downloads(monkeypatch):
    """Every product photo link answers with a photo; set `.broken` to have the other site fail."""
    site = SimpleNamespace(broken=False, asked=[])

    def download(url, folder):
        site.asked.append(url)
        if site.broken:
            raise remote_media.RemoteMediaError("Không tải được link này")
        return SimpleNamespace(photo=(photo_bytes(size=(1200, 1200)), "jpg"))

    monkeypatch.setattr(routes_articles.remote_media, "download", download)
    return site


def product(db, user, name="Cây lau nhà", **fields):
    row = add_product(db, user, name)
    for key, value in fields.items():
        setattr(row, key, value)
    db.commit()
    return row


def listed(client) -> dict[int, dict]:
    return {row["id"]: row for row in client.get(PRODUCTS).json()}


def post(db, me, status, **fields) -> None:
    db.add(Publication(platform="facebook", status=status, created_by_id=me.id, **fields))
    db.commit()


# What a product has


def test_each_product_says_how_far_its_video_and_its_photo_post_are(an, db, me, storage):
    nothing, drafted, queued, scheduled, out = (product(db, me, f"Món {n}") for n in range(5))
    videos = [make_video(db, storage, me, scene_count=1) for _ in range(4)]
    for video, row in zip(videos, (drafted, queued, scheduled, out), strict=True):
        db.add(VideoAffiliateProduct(video_id=video.id, product_id=row.id))
    db.commit()
    queue_item(db, page(db, me), videos[1], me)
    soon, past = datetime.now(UTC) + timedelta(hours=2), datetime.now(UTC) - timedelta(minutes=5)
    post(db, me, "scheduled", video_id=videos[2].id, scheduled_at=soon)
    post(db, me, "scheduled", video_id=videos[3].id, scheduled_at=past)  # its time has come: it is out

    rows = listed(an)
    assert [rows[one.id]["video_state"] for one in (nothing, drafted, queued, scheduled, out)] == [
        "none",
        "draft",
        "scheduled",
        "scheduled",
        "published",
    ]
    assert {row["photo_state"] for row in rows.values()} == {"none"}
    assert rows[nothing.id]["videos"] == []
    assert [(item["id"], item["state"]) for item in rows[queued.id]["videos"]] == [(videos[1].id, "scheduled")]


def test_each_product_lists_its_videos_newest_first_to_open_them(an, db, me, storage):
    row = product(db, me)
    old, new = (make_video(db, storage, me, scene_count=1) for _ in range(2))
    new.name = "Bản *Muse*"
    db.add_all(VideoAffiliateProduct(video_id=video.id, product_id=row.id) for video in (old, new))
    db.commit()
    post(db, me, "published", video_id=old.id)

    found = listed(an)[row.id]
    assert [(item["id"], item["state"]) for item in found["videos"]] == [(new.id, "draft"), (old.id, "published")]
    assert found["videos"][0]["name"] == "Bản Muse" and found["videos"][0]["created_at"]
    assert found["video_state"] == "published" and found["photo_posts"] == []


@pytest.mark.parametrize(
    "fields",
    [
        {"status": "draft"},
        {"url": None},
        {"note": "BỎ vì hết hàng"},
        {"pending_link": {"url": "https://s.shopee.vn/moi", "dismissed": False}},
    ],
)
def test_a_product_not_ready_is_not_offered_and_makes_no_post(an, db, me, fields):
    row = product(db, me, **fields)
    assert listed(an)[row.id]["ready_for_content"] is False
    refused = an.post(FROM_PRODUCT, json={"product_id": row.id})
    assert (refused.status_code, refused.json()["code"]) == (409, "product_not_ready"), refused.text


# "Tạo bài ảnh"


def test_a_photo_post_is_drafted_from_the_sheets_words_and_the_products_photo(an, db, me, downloads):
    row = product(db, me, image_url="https://cf.shopee.vn/file/a.jpg", price=179000, sold=200000, **WORDS)
    made = an.post(FROM_PRODUCT, json={"product_id": row.id})
    assert made.status_code == 201, made.text
    body = made.json()
    assert (body["kind"], body["status"], body["pinned_comment"]) == ("san_pham", "draft", "🛒 Link sản phẩm:")
    assert body["caption"] == (
        "Lau nhà không còng lưng\n\n✅ Tự vắt\n✅ Xoay 360°\n✅ Sàn khô nhanh\n\n"
        "💰 Giá chỉ từ 179.000đ — 200.000 lượt bán, 4,9★"
    )
    assert [one["name"] for one in body["products"]] == ["Cây lau nhà"]
    assert [one["source"] for one in body["images"]] == ["composite"]
    assert downloads.asked == ["https://cf.shopee.vn/file/a.jpg"]
    assert article_posts.PRODUCT_LINE in body["post_text"] and "shopee" not in body["post_text"]
    assert body["checks"]["blocking"] == [] and body["posts"] == []
    assert listed(an)[row.id]["photo_state"] == "draft"


def test_without_words_the_caption_stays_empty_and_the_photo_goes_in_plain(an, db, me, downloads):
    row = product(db, me, image_url="https://cf.shopee.vn/file/a.jpg", hook="", benefits=[])
    body = an.post(FROM_PRODUCT, json={"product_id": row.id}).json()
    assert body["caption"] == "" and [one["source"] for one in body["images"]] == ["link"]
    assert any("caption còn trống" in warning for warning in body["warnings"])


def test_a_photo_that_cannot_be_had_keeps_the_draft_and_says_so(an, db, me, downloads):
    downloads.broken = True
    row = product(db, me, image_url="https://cf.shopee.vn/file/a.jpg", **WORDS)
    made = an.post(FROM_PRODUCT, json={"product_id": row.id})
    assert made.status_code == 201, made.text
    assert made.json()["images"] == []
    assert any("Chưa tải được ảnh sản phẩm" in warning for warning in made.json()["warnings"])
    assert db.scalar(select(ArticleAffiliateProduct.product_id)) == row.id


def test_a_second_post_is_made_only_when_asked_again(an, db, me):
    row = product(db, me)
    first = an.post(FROM_PRODUCT, json={"product_id": row.id}).json()
    assert any("chưa có link ảnh" in warning for warning in first["warnings"])
    refused = an.post(FROM_PRODUCT, json={"product_id": row.id})
    assert (refused.status_code, refused.json()["code"]) == (409, "article_exists")
    assert an.post(FROM_PRODUCT, json={"product_id": row.id, "again": True}).status_code == 201
    assert len(db.scalars(select(Article)).all()) == 2


def test_only_my_own_product_makes_my_post(an, db, me):
    teammate = make_user(db, email="binh@doi.vn", name="Trần Bình")
    theirs = product(db, teammate, "Gối của Bình")
    refused = an.post(FROM_PRODUCT, json={"product_id": theirs.id})
    assert refused.status_code == 403 and db.scalars(select(Article)).all() == []
    assert an.post(FROM_PRODUCT, json={"product_id": 999999}).status_code == 404


# The assistant


def test_the_assistant_takes_the_next_products_and_makes_their_posts(mcp_client, db, storage):  # noqa: F811
    me, _, tokens, _ = grant(mcp_client, db)
    token = tokens["access_token"]
    teammate = make_user(db, email="binh@doi.vn", name="Trần Bình")
    cheap = product(db, me, "Chổi", price=50000, **WORDS)
    dear = product(db, me, "Cây lau nhà", price=300000, **WORDS)
    done = product(db, me, "Khăn")
    product(db, me, "Treo", note="TREO")
    product(db, teammate, "Gối của Bình")
    video = make_video(db, storage, me, scene_count=1)
    db.add(VideoAffiliateProduct(video_id=video.id, product_id=done.id))
    db.commit()

    def next_ids(todo: str) -> list[int]:
        answer = call(mcp_client, token, "list_affiliate_products", todo=todo, whose="all")
        assert not answer.get("isError"), answer
        return [row["id"] for row in payload(answer)["products"]]

    assert next_ids("video") == [dear.id, cheap.id]
    first = payload(call(mcp_client, token, "list_affiliate_products", todo="video"))["products"][0]
    assert (first["hook"], first["benefits"], first["video_state"]) == (WORDS["hook"], WORDS["benefits"], "none")

    made = call(mcp_client, token, "create_product_article", product_id=dear.id)
    assert not made.get("isError"), made
    article = payload(made)
    assert article["kind"] == "san_pham" and article["editor_url"].endswith(f"/articles/{article['id']}")
    assert dear.id not in next_ids("photo") and done.id in next_ids("photo")
    assert call(mcp_client, token, "create_product_article", product_id=dear.id)["isError"]

    swapped = call(mcp_client, token, "set_article_products", article_id=article["id"], product_ids=[cheap.id])
    assert payload(swapped)["products"] == [{"id": cheap.id, "name": "Chổi"}]
