""" "Tạo video nháp" on an affiliate product (routes_product_videos.py)."""

import pytest
from conftest import login, make_user
from sqlalchemy import select
from test_product_content import WORDS, downloads, listed, product  # noqa: F401  (downloads is a fixture)

from reels_api import outro, product_content
from reels_api.models import Job, Scene, Video, VideoAffiliateProduct

FROM_PRODUCT = "/api/product-videos"
PHOTO = "https://cf.shopee.vn/file/a.jpg"


@pytest.fixture
def me(db):
    return make_user(db)


@pytest.fixture
def an(client, me):
    login(client)
    return client


def scenes_of(db, video_id: int) -> list[Scene]:
    found = db.scalars(select(Scene).where(Scene.video_id == video_id).order_by(Scene.position, Scene.id))
    return [scene for scene in found if not outro.is_outro(scene)]


def test_a_video_is_drafted_from_the_sheets_words_with_the_product_attached(an, db, me, downloads):  # noqa: F811
    row = product(db, me, image_url=PHOTO, price=179000, **WORDS)
    made = an.post(FROM_PRODUCT, json={"product_id": row.id})
    assert made.status_code == 201, made.text
    video_id = made.json()["id"]
    assert made.json()["warnings"] == []
    db.expire_all()
    scenes = scenes_of(db, video_id)
    assert [scene.text for scene in scenes] == [
        "Lau nhà không còng lưng",
        "Cây lau nhà",
        "Tự vắt",
        "Xoay 360°",
        "Sàn khô nhanh",
        "Giá chỉ từ *179.000đ*\nLink ở bình luận",
    ]
    assert scenes[0].is_title and scenes[-1].voice_text == product_content.PRICE_VOICE
    assert all(scene.image_key and scene.image_source == PHOTO for scene in scenes)
    assert downloads.asked == [PHOTO]
    assert db.get(VideoAffiliateProduct, (video_id, row.id)) is not None
    assert db.get(Video, video_id).caption.startswith("Lau nhà không còng lưng")
    assert db.scalars(select(Job)).all() == []  # nothing written by AI, nothing rendered
    assert listed(an)[row.id]["video_state"] == "draft"


def test_without_words_the_video_holds_the_name_and_the_price_and_says_so(an, db, me):
    row = product(db, me, hook="", benefits=[], price=99000)
    made = an.post(FROM_PRODUCT, json={"product_id": row.id}).json()
    db.expire_all()
    assert [scene.text for scene in scenes_of(db, made["id"])] == [
        "Cây lau nhà",
        "Giá chỉ từ *99.000đ*\nLink ở bình luận",
    ]
    assert db.get(Video, made["id"]).caption == ""
    assert any("Hook" in warning for warning in made["warnings"])
    assert any("chưa có ảnh" in warning for warning in made["warnings"])


def test_a_picture_that_cannot_be_had_keeps_the_video_and_says_so(an, db, me, downloads):  # noqa: F811
    downloads.broken = True
    row = product(db, me, image_url=PHOTO, **WORDS)
    made = an.post(FROM_PRODUCT, json={"product_id": row.id})
    assert made.status_code == 201, made.text
    assert any("Chưa gắn được ảnh" in warning for warning in made.json()["warnings"])
    assert db.get(Video, made.json()["id"]) is not None


def test_a_second_video_is_made_only_when_asked_again(an, db, me):
    row = product(db, me)
    assert an.post(FROM_PRODUCT, json={"product_id": row.id}).status_code == 201
    refused = an.post(FROM_PRODUCT, json={"product_id": row.id})
    assert (refused.status_code, refused.json()["code"]) == (409, "video_exists")
    assert an.post(FROM_PRODUCT, json={"product_id": row.id, "again": True}).status_code == 201


def test_only_my_own_ready_products_make_a_video(an, db, me):
    theirs = product(db, make_user(db, email="binh@doi.vn", name="Trần Bình"), "Món của Bình")
    refused = an.post(FROM_PRODUCT, json={"product_id": theirs.id})
    assert (refused.status_code, refused.json()["code"]) == (403, "not_owner")
    waiting = product(db, me, "Món nháp", status="draft")
    refused = an.post(FROM_PRODUCT, json={"product_id": waiting.id})
    assert (refused.status_code, refused.json()["code"]) == (409, "product_not_ready")
    assert db.scalars(select(Video)).all() == []


def test_a_listings_long_name_is_cut_to_what_a_scene_can_show(db, me):
    row = product(db, me, "[CÔNG SUẤT 2000W] Bếp điện từ đơn Kangaroo KGIC20S1 phím cảm ứng, mặt kính - Bảo hành")
    assert product_content.short_name(row) == "Bếp điện từ đơn Kangaroo KGIC20S1 phím cảm"
