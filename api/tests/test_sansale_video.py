"""A "Săn Sale" video (docs/decisions/2026-12-05-sansale-video-kind.md): made from an episode alone, with no scenes, no
script and no job; edited a part at a time; and told when its data changed after the last render."""

import io

import pytest
from conftest import first_topic, login, make_user
from PIL import Image
from sqlalchemy import func, select
from test_affiliate_accounts import product
from test_sansale import BUILD, REVIEW, REVIEW_READY

from reels_api import sansale
from reels_api.models import Job, Scene, User, Video, VideoAffiliateProduct


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


def make(an, db, kind="sansale-buildpc", episode=BUILD, **extra):
    body = {"topic": "", "knowledge_topic_id": first_topic(db).id, "kind": kind, "episode": episode, **extra}
    return an.post("/api/videos", json=body)


def problems(response) -> dict:
    return {item["id"]: item for item in response.json()["sansale"]["problems"]}


def test_an_episode_makes_a_video_with_no_scenes_no_script_and_no_job(an, db):
    response = make(an, db)
    assert response.status_code == 201, response.text
    body = response.json()
    video = db.get(Video, body["id"])
    assert video.kind == "sansale-buildpc" and not video.has_script and video.topic == "INTEL CORE I5-12400F"
    assert db.scalar(select(func.count()).where(Scene.video_id == video.id)) == 0
    assert db.scalar(select(func.count()).select_from(Job)) == 0
    assert body["kind"] == "sansale-buildpc" and body["can_render"] is False and body["scenes"] == []
    assert body["sansale"]["episode"]["hook"] == BUILD["hook"] and body["sansale"]["rendered"] is False
    # Nothing is wrong with the data; the post still has no title and no affiliate link.
    assert set(problems(response)) == {"no_title", "no_affiliate", "no_photo"}


def test_the_page_is_told_how_long_the_video_will_be(an, db):
    plain = make(an, db)
    assert plain.json()["sansale"]["seconds"] == 15.0
    feature = {"label": "WI-FI 6", "sub": "", "caption": "Có sẵn wifi.", "focus": None, "icon": "wifi"}
    saved = patch(an, plain.json()["id"], episode={"features": [feature, feature]})
    assert saved.json()["sansale"]["seconds"] == 21.4  # 15 s and two scenes of 3.2 s


def test_a_review_is_made_the_same_way_with_its_review_block(an, db):
    response = make(an, db, kind="sansale-review", episode=REVIEW)
    assert response.status_code == 201, response.text
    assert response.json()["sansale"]["episode"]["review"]["score"] == 8.5


def test_a_bad_episode_is_refused_and_nothing_is_made(an, db):
    response = make(an, db, episode={**BUILD, "theme": "nope"})
    assert response.status_code == 422 and response.json()["code"] == "invalid_sansale"
    assert make(an, db, episode=None).status_code == 422
    assert make(an, db, mode="manual").status_code == 422
    assert db.scalar(select(func.count()).select_from(Video)) == 0


def test_a_video_of_scenes_is_still_chia_canh(an, db):
    response = an.post("/api/videos", json={"topic": "x", "knowledge_topic_id": first_topic(db).id, "mode": "manual"})
    assert response.status_code == 201
    body = response.json()
    assert body["kind"] == "chia-canh" and body["sansale"] is None


@pytest.mark.parametrize(("kind", "episode"), [("sansale-buildpc", BUILD), ("sansale-review", REVIEW_READY)])
def test_both_kinds_queue_the_sansale_render_job(an, db, kind, episode):
    if kind == "sansale-review":  # a render needs the feature's picture, which can only be added once the video exists
        episode = {**episode, "features": [{**episode["features"][0], "photo_media": None}]}
    video_id = make(an, db, kind=kind, episode=episode).json()["id"]
    if kind == "sansale-review":
        out = io.BytesIO()
        Image.new("RGB", (900, 900), (20, 30, 40)).save(out, "PNG")
        added = an.post(f"/api/sansale/{video_id}/photos", files={"file": ("a.png", out.getvalue(), "image/png")})
        assert added.status_code == 201, added.text
        feature = {**episode["features"][0], "photo_media": added.json()["media_id"]}
        assert an.patch(f"/api/sansale/{video_id}", json={"episode": {"features": [feature]}}).status_code == 200
    response = an.post(f"/api/videos/{video_id}/render")
    assert response.status_code == 200, response.text
    job = db.scalar(select(Job).where(Job.video_id == video_id))
    assert (job.kind, job.status) == ("sansale_render", "queued")
    assert response.json()["status"] == "queued"


def test_an_episode_that_is_not_filled_in_is_not_rendered(an, db):
    video_id = make(an, db).json()["id"]
    an.patch(f"/api/sansale/{video_id}", json={"episode": {"brand": ""}})
    response = an.post(f"/api/videos/{video_id}/render")
    assert response.status_code == 409 and response.json()["code"] == "sansale_blocked"
    assert db.scalar(select(func.count()).select_from(Job)) == 0


def patch(an, video_id, **body):
    return an.patch(f"/api/sansale/{video_id}", json=body)


def rendered(db, video_id):
    """As if a render had finished on the data now stored."""
    video = db.get(Video, video_id)
    video.sansale = {**video.sansale, "rendered": sansale.signature(video.sansale["episode"], video.kind)}
    db.commit()


def test_a_partial_change_keeps_the_rest_and_returns_the_fresh_problems(an, db):
    video_id = make(an, db).json()["id"]
    response = patch(an, video_id, episode={"variants": {"hook": "slam"}, "stamp": "HOT"})
    assert response.status_code == 200, response.text
    episode = response.json()["sansale"]["episode"]
    assert episode["variants"] == {**BUILD["variants"], "hook": "slam"} and episode["stamp"] == "HOT"
    assert episode["hook"] == BUILD["hook"]
    response = patch(an, video_id, post_title="CPU 6 nhân giảm 550K")
    assert "no_title" not in problems(response) and response.json()["title"] == "CPU 6 nhân giảm 550K"


def test_a_change_after_a_render_says_so_until_it_is_rendered_again(an, db):
    video_id = make(an, db).json()["id"]
    rendered(db, video_id)
    assert "outdated" not in problems(patch(an, video_id, post_title="Tiêu đề"))  # the title is not in the MP4
    response = patch(an, video_id, episode={"hook": ["A", "B", "C"]})
    assert problems(response)["outdated"]["message"] == "Dữ liệu đã đổi, chưa render lại."
    assert response.json()["sansale"]["outdated"] is True
    rendered(db, video_id)
    assert "outdated" not in problems(patch(an, video_id, post_title="Khác"))
    # A new template (colours, font) needs a new render too.
    assert "outdated" in problems(patch(an, video_id, episode={"theme": "aurora"}))
    rendered(db, video_id)
    assert "outdated" in problems(patch(an, video_id, episode={"variants": {"price": "tag"}}))


def test_a_price_change_restarts_its_age_and_other_changes_do_not(an, db):
    video_id = make(an, db).json()["id"]
    video = db.get(Video, video_id)
    old = "2026-12-01T00:00:00+00:00"
    video.sansale = {**video.sansale, "episode": {**video.sansale["episode"], "priced_at": old}}
    db.commit()
    first = patch(an, video_id, episode={"stamp": "HOT"})
    assert first.json()["sansale"]["episode"]["priced_at"] == old and "price_old" in problems(first)
    second = patch(an, video_id, episode={"dealPrice": 2_300_000})
    assert second.json()["sansale"]["episode"]["priced_at"] != old and "price_old" not in problems(second)


def test_what_is_half_typed_is_kept_and_named(an, db):
    video_id = make(an, db).json()["id"]
    response = patch(an, video_id, episode={"hook": ["", "GIẢM", "550K?!"], "dealPrice": 3_000_000})
    assert response.status_code == 200, response.text
    got = problems(response)
    assert response.json()["sansale"]["episode"]["hook"][0] == "" and {"empty", "price_order"} <= set(got)
    assert got["price_order"]["field"] == "sansale-price"
    assert patch(an, video_id, episode={"theme": "nope"}).status_code == 422


def test_only_a_sansale_video_has_an_episode_to_edit(an, db):
    scenes = an.post("/api/videos", json={"topic": "x", "knowledge_topic_id": first_topic(db).id, "mode": "manual"})
    response = patch(an, scenes.json()["id"], post_title="x")
    assert response.status_code == 409 and response.json()["code"] == "not_sansale"
    assert patch(an, 999_999, post_title="x").status_code == 404


def review_of(an, db, name="Bàn phím cơ Aula AU75", price=1_119_000, reference=1_399_000, **extra):
    me = db.scalars(select(User)).first()
    row = product(db, me, name=name, price=price, image_key="products/1/abc")
    body = {"topic": "", "kind": "sansale-review", "product_id": row.id, "reference_price": reference, **extra}
    return row, an.post("/api/videos", json=body)


def test_a_review_is_made_from_a_stock_product_with_its_photo_and_price(an, db):
    row, response = review_of(an, db)
    assert response.status_code == 201, response.text
    data = response.json()["sansale"]["episode"]
    assert (data.get("photo"), data["dealPrice"], data["oldPrice"], data["series"]) == (
        row.id,
        1_119_000,
        1_399_000,
        "review",
    )
    assert data["variants"]["outro"] == "cta" and data["cta"] == ["LINK DEAL", "Ở BÌNH LUẬN"]
    video = db.get(Video, response.json()["id"])
    assert video.kind == "sansale-review" and video.knowledge_topic_id == row.knowledge_topic_id
    assert db.scalars(
        select(VideoAffiliateProduct.product_id).where(VideoAffiliateProduct.video_id == video.id)
    ).all() == [row.id]


def test_a_review_made_from_a_product_waits_for_its_texts_before_rendering(an, db):
    _, response = review_of(an, db)
    found = {item["id"] for item in response.json()["sansale"]["problems"]}
    assert {"empty", "no_title", "no_score"} <= found and "no_affiliate" not in found
    assert response.json()["sansale"]["episode"]["review"]["score"] is None
    refused = an.post(f"/api/videos/{response.json()['id']}/render")
    assert refused.status_code == 409 and refused.json()["code"] == "sansale_blocked"


def test_a_new_review_starts_on_aurora_then_differs_from_the_latest_review_and_keeps_the_cta_outro(an, db):
    _, first = review_of(an, db)
    one = first.json()["sansale"]["episode"]
    assert one["theme"] == "aurora" and one["variants"]["outro"] == "cta"
    _, second = review_of(an, db, name="Chuột Logitech G304")
    two = second.json()["sansale"]["episode"]
    styles = lambda e: {k: v for k, v in e["variants"].items() if k != "outro"}  # noqa: E731 - a test helper
    assert two["theme"] != one["theme"] and styles(two) != styles(one) and two["variants"]["outro"] == "cta"
    _, picked = review_of(an, db, name="Tai nghe Sony", look=9)
    assert picked.json()["sansale"]["episode"]["theme"] == "aurora"


def test_a_review_needs_a_display_name_for_a_long_name_or_one_with_a_bar(an, db):
    long_name = "Bàn phím cơ Aula AU75 | Gasket, hot-swap | Bản 3 mode, bảo hành 12 tháng"
    _, refused = review_of(an, db, name=long_name)
    assert refused.status_code == 422 and "Tên hiển thị" in refused.json()["message"]
    _, made = review_of(an, db, name=long_name, display_name="Aula AU75 3 mode")
    assert made.status_code == 201 and "|" not in made.json()["sansale"]["episode"]["brand"]
    assert "*AU75*" in made.json()["sansale"]["episode"]["brand"]


def test_a_review_refuses_a_missing_reference_price_a_price_not_above_the_deal_and_an_unusable_product(an, db):
    me = db.scalars(select(User)).first()
    row = product(db, me, name="Chuột", price=500_000)
    base = {"topic": "", "kind": "sansale-review", "product_id": row.id}
    assert an.post("/api/videos", json=base).json()["code"] == "review_without_reference"
    assert an.post("/api/videos", json={**base, "reference_price": 500_000}).status_code == 422
    pending = product(db, me, name="Chờ duyệt", status="pending")
    refused = an.post("/api/videos", json={**base, "product_id": pending.id, "reference_price": 900_000})
    assert refused.status_code == 409 and refused.json()["code"] == "product_not_approved"
    assert db.scalar(select(func.count()).select_from(Video)) == 0


# --- Posting a rendered Săn Sale video (no scenes: "current" means the episode's own fingerprint, not the scenes') ---


def with_mp4(db, storage, video_id) -> None:
    """As if a render had finished and the video had been approved (the review gate) on the data now stored."""
    video = db.get(Video, video_id)
    video.mp4_key = f"videos/{video.id}/video-x.mp4"
    storage.save_bytes(video.mp4_key, b"mp4 bytes")
    signature = sansale.signature(video.sansale["episode"], video.kind)
    video.rendered_signature, video.approved_signature, video.review_status = signature, signature, "approved"
    video.sansale = {**video.sansale, "rendered": signature}
    db.commit()


def test_a_rendered_sansale_video_can_be_posted(an, db, storage):
    from test_publish import fanpage_id

    video_id = make(an, db).json()["id"]
    with_mp4(db, storage, video_id)
    response = an.post(f"/api/videos/{video_id}/publish", json={"fanpage_id": fanpage_id(db, db.scalar(select(User)))})
    assert response.status_code == 200, response.text
    assert response.json()["active_job"]["kind"] == "publish"


def test_a_sansale_video_edited_after_its_render_is_not_posted(an, db, storage):
    from test_publish import fanpage_id

    video_id = make(an, db).json()["id"]
    with_mp4(db, storage, video_id)
    assert patch(an, video_id, episode={"theme": "aurora"}).status_code == 200
    response = an.post(f"/api/videos/{video_id}/publish", json={"fanpage_id": fanpage_id(db, db.scalar(select(User)))})
    assert response.status_code == 409 and response.json()["code"] == "mp4_outdated"


def test_the_status_of_a_sansale_video_follows_its_own_fingerprint_not_the_scenes(an, db, storage):
    video_id = make(an, db).json()["id"]
    with_mp4(db, storage, video_id)
    body = an.get(f"/api/videos/{video_id}").json()
    assert body["mp4_outdated"] is False and body["sansale"]["outdated"] is False
    saved = patch(an, video_id, episode={"theme": "aurora"}).json()
    assert saved["mp4_outdated"] is True and saved["sansale"]["outdated"] is True


def test_a_picture_uploaded_after_the_review_was_made_reaches_the_video(an, db, storage):
    me = db.scalars(select(User)).first()
    row = product(db, me, name="Bàn phím cơ Aula AU75", price=1_119_000)
    body = {"topic": "", "kind": "sansale-review", "product_id": row.id, "reference_price": 1_399_000}
    made = an.post("/api/videos", json=body)
    assert made.status_code == 201, made.text
    assert made.json()["sansale"]["episode"].get("photo") is None
    assert "no_photo" in problems(made)  # the box says the product has no picture yet
    out = io.BytesIO()
    Image.new("RGB", (600, 300), "red").save(out, "JPEG")
    sent = an.post(f"/api/affiliate-products/{row.id}/image", files={"file": ("a.jpg", out.getvalue(), "image/jpeg")})
    assert sent.status_code == 200, sent.text
    after = an.get(f"/api/videos/{made.json()['id']}")
    assert after.json()["sansale"]["episode"]["photo"] == row.id
    assert "no_photo" not in problems(after)


def test_a_video_that_has_its_own_picture_is_not_told_the_product_has_none(an, db):
    me = db.scalars(select(User)).first()
    row = product(db, me, name="Chuột", price=500_000)
    made = an.post(
        "/api/videos", json={"topic": "", "kind": "sansale-review", "product_id": row.id, "reference_price": 900_000}
    )
    video = db.get(Video, made.json()["id"])
    video.sansale = {**video.sansale, "episode": {**video.sansale["episode"], "photo_media": "m1"}}
    db.commit()
    assert "no_photo" not in problems(an.get(f"/api/videos/{video.id}"))


def test_a_review_names_the_shop_only_once_it_is_ticked_and_then_follows_it(an, db):
    me = db.scalars(select(User)).first()
    row = product(db, me, name="Bàn phím cơ Aula AU75", price=1_310_000, shop_name="Flash Titan")
    body = {"topic": "", "kind": "sansale-review", "product_id": row.id, "reference_price": 1_399_000}
    made = an.post("/api/videos", json=body)
    assert made.status_code == 201, made.text
    video_id = made.json()["id"]
    data = made.json()["sansale"]["episode"]
    # The product's shop is there for the page, but not named: there may be no booking with it.
    assert data["shop"] == "Flash Titan" and "say_shop" not in data and "voice" not in data
    assert data["captions"][3] == "Link mua ở bình luận ghim nhé!"
    ticked = patch(an, video_id, episode={"say_shop": True})
    assert ticked.status_code == 200, ticked.text
    data = ticked.json()["sansale"]["episode"]
    assert data["captions"][3] == "Giá này săn ở shop Flash Titan, link ở bình luận ghim!"
    assert "một củ ba mốt ở shop Flash Titan" in data["voice"]["lines"]["outro"]
    assert data["voice"]["on"] is False and "Shopee" not in str(data["captions"]) + str(data["voice"])
    # A new shop typed on the page makes the words again; words the member wrote are left alone.
    again = patch(an, video_id, episode={"shop": "Hoàng Hà"}).json()["sansale"]["episode"]
    assert "ở shop Hoàng Hà" in again["voice"]["lines"]["outro"]
    patch(an, video_id, episode={"captions": [*again["captions"][:3], "Câu của tôi"]})
    kept = patch(an, video_id, episode={"shop": "Khác"}).json()["sansale"]["episode"]
    assert kept["captions"][3] == "Câu của tôi"
    # Unticked: the shop stays in its box, the words that were made for it go.
    off = patch(an, video_id, episode={"say_shop": False}).json()["sansale"]["episode"]
    assert "say_shop" not in off and off["shop"] == "Khác" and "ở shop" not in str(off.get("voice", {}))


def test_a_review_of_a_product_without_a_shop_keeps_the_plain_closing(an, db):
    me = db.scalars(select(User)).first()
    row = product(db, me, name="Chuột", price=500_000, shop_name="")
    made = an.post(
        "/api/videos", json={"topic": "", "kind": "sansale-review", "product_id": row.id, "reference_price": 900_000}
    )
    data = made.json()["sansale"]["episode"]
    assert "shop" not in data and "voice" not in data and data["captions"][3] == "Link mua ở bình luận ghim nhé!"


def typed_review(an, db, manual=None, **extra):
    manual = {"name": "Bàn phím cơ Aula AU75", "price": 1_119_000, "url": "https://s.shopee.vn/abc", **(manual or {})}
    body = {
        "topic": "",
        "kind": "sansale-review",
        "manual": manual,
        "reference_price": 1_399_000,
        "knowledge_topic_id": first_topic(db).id,
        **extra,
    }
    return an.post("/api/videos", json=body)


def test_a_review_is_made_from_a_typed_in_product_without_the_stock(an, db):
    response = typed_review(an, db)
    assert response.status_code == 201, response.text
    data = response.json()["sansale"]["episode"]
    assert (data.get("photo"), data["dealPrice"], data["oldPrice"], data["buy_link"]) == (
        None,
        1_119_000,
        1_399_000,
        "https://s.shopee.vn/abc",
    )
    assert "AU75" in data["brand"]
    video = db.get(Video, response.json()["id"])
    assert video.kind == "sansale-review" and video.knowledge_topic_id == first_topic(db).id
    assert db.scalars(select(VideoAffiliateProduct).where(VideoAffiliateProduct.video_id == video.id)).all() == []


def test_a_typed_in_review_keeps_the_same_rules_as_a_stock_one(an, db):
    assert typed_review(an, db, {"price": 1_399_000}).status_code == 422  # not below the reference price
    assert typed_review(an, db, {"name": "  "}).status_code == 422
    assert typed_review(an, db, {"url": "khong-phai-link"}).status_code == 422
    assert typed_review(an, db, {"name": "Aula | AU75 | 3 mode"}).status_code == 422  # needs a display name
    assert typed_review(an, db, {"name": "Aula | AU75 | 3 mode"}, display_name="Aula AU75").status_code == 201
    assert (
        typed_review(an, db, knowledge_topic_id=None).status_code == 422
    )  # a typed-in product has no group of its own
