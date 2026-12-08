"""A "Săn Sale Build PC" episode made from a part of a Cấu hình (docs/decisions/2026-12-05-sansale-buildpc-page.md): the
data is filled in from the part, the parts hunted before are `owned`, and the look differs from the episode before."""

import pytest
from conftest import first_topic, login, make_user
from sqlalchemy import select
from test_affiliate_accounts import product

from reels_api import sansale
from reels_api.models import BuildpcSlot, User, Video, VideoAffiliateProduct

CONFIGS = "/api/buildpc-configs"


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


def config(an, db) -> dict:
    body = {"name": "Cấu hình 1", "knowledge_topic_id": first_topic(db).id, "platform": "Intel", "budget": 30_000_000}
    return an.post(CONFIGS, json=body).json()


def choose(an, db, made, position, name, price, reference):
    """The part takes a product of the stock and a reference price."""
    me = db.scalars(select(User)).first()
    row = product(db, me, name=name, price=price)
    fields = {"product_id": row.id, "reference_price": reference}
    answer = an.put(f"{CONFIGS}/{made['id']}/slots/{position}", json=fields)
    assert answer.status_code == 200, answer.text
    return row


def episode(an, made, position, **extra):
    slot_id = next(s["id"] for s in made["slots"] if s["position"] == position)
    body = {"topic": "", "knowledge_topic_id": 0, "kind": "sansale-buildpc", "slot_id": slot_id, **extra}
    return an.post("/api/videos", json=body)


def test_a_part_makes_an_episode_filled_in_from_it(an, db):
    made = config(an, db)
    row = choose(an, db, made, 1, "Main ASUS TUF B760M-PLUS WIFI", 2_700_000, 3_400_000)
    response = episode(an, made, 1)
    assert response.status_code == 201, response.text
    body = response.json()
    data = body["sansale"]["episode"]
    assert data["tap"] == 1 and data["slot"] == "MAINBOARD" and data["art"] == "main" and data["owned"] == []
    assert data["oldPrice"] == 3_400_000 and data["dealPrice"] == 2_700_000
    assert data["hook"] == ["MAINBOARD", "GIẢM", "700K"] and data["next"] == "CPU" and data["poll"] == ["CPU", "RAM"]
    assert "*B760M-PLUS*" in data["brand"] and data["callout"]["sub"] == "INTEL"
    # The draft respects the template's limits: only the post's title is left to write.
    assert {p["id"] for p in body["sansale"]["problems"]} == {"no_title", "no_photo"}
    video = db.get(Video, body["id"])
    slot = db.scalars(select(BuildpcSlot).where(BuildpcSlot.position == 1)).one()
    assert slot.video_id == video.id and video.knowledge_topic_id == made["knowledge_topic_id"]
    assert db.scalars(
        select(VideoAffiliateProduct.product_id).where(VideoAffiliateProduct.video_id == video.id)
    ).all() == [row.id]
    assert an.get(f"{CONFIGS}/{made['id']}").json()["slots"][0]["video_state"] == "Chưa render"


def test_the_next_episode_owns_the_parts_before_it_and_looks_different(an, db):
    made = config(an, db)
    choose(an, db, made, 1, "Main ASUS TUF B760M", 2_700_000, 3_400_000)
    choose(an, db, made, 2, "CPU Intel Core i5-12400F", 2_350_000, 2_900_000)
    first = episode(an, made, 1).json()["sansale"]["episode"]
    second = episode(an, made, 2).json()["sansale"]["episode"]
    assert second["owned"] == [
        {"slot": "MAINBOARD", "name": "B760M", "price": 2_700_000, "saved": 700_000, "art": "main"}
    ]
    assert second["art"] == "cpu" and second["shortName"] == "i5-12400F"
    # A whole PC keeps one look, unless the member asks for a different one.
    assert second["theme"] == first["theme"] and second["variants"] == first["variants"]
    assert second["fx"]["transition"] == first["fx"]["transition"]
    third = episode_of(an, made, 3, db, different_look=True)
    assert third["theme"] != second["theme"] and third["variants"] != second["variants"]


def episode_of(an, made, position, db, **extra) -> dict:
    choose(an, db, made, position, f"Linh kiện {position} model X{position}00", 1_000_000, 1_500_000)
    return episode(an, made, position, **extra).json()["sansale"]["episode"]


def test_the_list_says_the_real_state_of_each_episode(an, db):
    made = config(an, db)
    choose(an, db, made, 1, "Main ASUS TUF B760M-PLUS WIFI D4 Gaming Series Long Name", 2_700_000, 3_400_000)
    video = episode(an, made, 1, display_name="TUF B760M").json()
    slot = an.get(f"{CONFIGS}/{made['id']}").json()["slots"][0]
    assert slot["short_name"] == "B760M"
    assert [tag["id"] for tag in slot["video_tags"]] == ["rendered", "no_title"]
    assert slot["video_tags"][0] == {"id": "rendered", "text": "Chưa render", "warn": True}

    row = db.get(Video, video["id"])
    row.sansale = {**row.sansale, "post_title": "Main TUF chỉ 2,7 triệu", "rendered": "old"}
    row.mp4_key = "videos/1/final.mp4"
    row.sansale["episode"]["priced_at"] = "2020-01-01T00:00:00+00:00"
    db.commit()
    tags = an.get(f"{CONFIGS}/{made['id']}").json()["slots"][0]["video_tags"]
    assert [tag["id"] for tag in tags] == ["rendered", "outdated", "price_old"]
    assert tags[0]["warn"] is False and all(tag["warn"] for tag in tags[1:])


def test_a_part_the_template_does_not_draw_gets_a_neutral_frame_not_the_main_boards_picture(an, db):
    made = config(an, db)
    choose(an, db, made, 6, "Card đồ họa RTX 4060 8GB", 9_000_000, 10_500_000)
    choose(an, db, made, 4, "SSD NVMe 1TB", 1_450_000, 1_900_000)
    gpu = episode(an, made, 6).json()["sansale"]["episode"]
    assert gpu["slot"] == "GPU" and gpu["art"] == "none"
    assert episode(an, made, 4).json()["sansale"]["episode"]["art"] == "ssd"


def test_the_member_can_pick_the_look(an, db):
    made = config(an, db)
    choose(an, db, made, 1, "Main ASUS TUF B760M", 2_700_000, 3_400_000)
    data = episode(an, made, 1, look=3).json()["sansale"]["episode"]
    theme, variants, transition = sansale.look(3)
    assert (data["theme"], data["variants"], data["fx"]["transition"]) == (theme, variants, transition)
    choose(an, db, made, 2, "CPU Intel Core i5-12400F", 2_350_000, 2_900_000)
    assert episode(an, made, 2, look=11).status_code == 422  # there are ten looks


def test_a_part_that_cannot_make_an_episode_says_why_and_nothing_is_made(an, db):
    made = config(an, db)
    assert episode(an, made, 1).json()["code"] == "slot_without_product"
    me = db.scalars(select(User)).first()
    row = product(db, me, name="Main", price=2_700_000)
    an.put(f"{CONFIGS}/{made['id']}/slots/1", json={"product_id": row.id})
    assert episode(an, made, 1).json()["code"] == "slot_without_reference"
    an.put(f"{CONFIGS}/{made['id']}/slots/1", json={"reference_price": 2_700_000})
    refused = episode(an, made, 1)
    assert refused.status_code == 422 and "Giá deal phải thấp hơn" in refused.json()["message"]
    assert db.scalar(select(Video.id)) is None
    an.put(f"{CONFIGS}/{made['id']}/slots/1", json={"reference_price": 3_400_000})
    assert episode(an, made, 1, kind="sansale-review").status_code == 422
    assert episode(an, made, 1).status_code == 201
    assert episode(an, made, 1).json()["code"] == "slot_has_episode"


def test_a_long_name_or_one_with_a_bar_needs_a_display_name_and_the_video_uses_it(an, db):
    made = config(an, db)
    choose(an, db, made, 1, "Main ASUS TUF B760M | Bản WIFI D4 | Bảo hành 36 tháng chính hãng", 2_700_000, 3_400_000)
    refused = episode(an, made, 1)
    assert refused.status_code == 422 and "Tên hiển thị" in refused.json()["message"]
    assert episode(an, made, 1, display_name="   ").status_code == 422
    data = episode(an, made, 1, display_name="TUF B760M-PLUS WIFI D4").json()["sansale"]["episode"]
    assert "|" not in data["brand"] and data["brand"].startswith("TUF *B760M-PLUS*")
    assert data["captions"][1] == "TUF B760M-PLUS WIFI D4"


def test_a_short_name_needs_no_display_name_but_may_have_one(an, db):
    made = config(an, db)
    choose(an, db, made, 1, "Main ASUS TUF B760M", 2_700_000, 3_400_000)
    data = episode(an, made, 1, display_name="Main TUF B760M").json()["sansale"]["episode"]
    assert data["captions"][1] == "Main TUF B760M"


def test_the_internal_name_is_made_from_the_configuration_the_part_and_the_short_name(an, db):
    made = config(an, db)
    choose(an, db, made, 2, "i5 14400F", 3_500_000, 4_200_000)
    video = episode(an, made, 2).json()
    short = video["sansale"]["episode"]["shortName"]
    label = video["sansale"]["episode"]["callout"]["label"]
    assert video["name"].startswith("Intel · 30tr · Tập 2/8 · ")
    assert video["name"].endswith(short) and label.casefold() in video["name"].casefold()

    # A new short name renames the video while its name is still the app's own.
    saved = an.patch(f"/api/sansale/{video['id']}", json={"episode": {"shortName": "I5 MỚI"}}).json()
    assert saved["name"].endswith("I5 MỚI")

    # A name a member typed stays.
    assert an.patch(f"/api/videos/{video['id']}", json={"name": "Tên của tôi"}).status_code == 200
    saved = an.patch(f"/api/sansale/{video['id']}", json={"episode": {"shortName": "KHÁC"}}).json()
    assert saved["name"] == "Tên của tôi"


def test_episode_1_gets_an_intro_long_for_the_groups_first_configuration_and_short_after(an, db):
    first = config(an, db)
    choose(an, db, first, 1, "Main ASUS TUF B760M", 2_700_000, 3_400_000)
    choose(an, db, first, 2, "CPU Intel Core i5-12400F", 2_350_000, 2_900_000)
    video = episode(an, first, 1).json()
    data = video["sansale"]["episode"]
    assert data["intro"]["on"] is True and data["intro"]["variant"] == "long"
    lines = {line["key"]: line for line in video["sansale"]["voice"]["lines"]}
    assert lines["intro1"]["text"].startswith("Dạo này đang có một kiểu ráp máy")
    assert [scene["key"] for scene in video["sansale"]["scenes"][:4]] == ["intro1", "intro2", "intro3", "hook"]
    assert "intro" not in episode(an, first, 2).json()["sansale"]["episode"]

    second = config(an, db)
    choose(an, db, second, 1, "Main MSI B650M", 3_000_000, 3_600_000)
    assert episode(an, second, 1).json()["sansale"]["episode"]["intro"]["variant"] == "short"


def test_an_episode_1_made_before_intros_gets_the_full_one_when_it_is_turned_on(an, db):
    made = config(an, db)
    choose(an, db, made, 1, "Main ASUS TUF B760M", 2_700_000, 3_400_000)
    video_id = episode(an, made, 1).json()["id"]
    row = db.get(Video, video_id)
    old = {k: v for k, v in row.sansale["episode"].items() if k not in ("intro", "voice")}
    row.sansale = {**row.sansale, "episode": old}
    db.commit()
    saved = an.patch(f"/api/sansale/{video_id}", json={"episode": {"intro": {"on": True}}}).json()
    data = saved["sansale"]["episode"]
    assert data["intro"]["variant"] == "long" and data["intro"]["captions"]["intro3"].startswith("8 món")
    assert data["voice"]["lines"]["intro3"].startswith("Tám món") and data["voice"]["on"] is False


def type_in(an, made, position, name, price, reference):
    """The part takes a product typed in (its name and deal price) and a reference price."""
    fields = {"manual": {"name": name, "price": price}, "reference_price": reference}
    answer = an.put(f"{CONFIGS}/{made['id']}/slots/{position}", json=fields)
    assert answer.status_code == 200, answer.text
    return answer.json()["slots"][position - 1]


def test_a_part_with_a_typed_in_product_makes_an_episode_without_the_stock(an, db):
    made = config(an, db)
    slot = type_in(an, made, 1, "Main ASUS TUF B760M-PLUS WIFI", 2_760_000, 3_680_000)
    assert slot["product"] is None
    assert slot["manual"] == {"name": "Main ASUS TUF B760M-PLUS WIFI", "price": 2_760_000, "url": ""}
    response = episode(an, made, 1)
    assert response.status_code == 201, response.text
    data = response.json()["sansale"]["episode"]
    assert (data["oldPrice"], data["dealPrice"]) == (3_680_000, 2_760_000)
    assert "photo" not in data  # no stock product, so no stock picture
    assert db.scalar(select(VideoAffiliateProduct.video_id)) is None  # no stock product, so no link on the video yet
    assert an.get(CONFIGS).json()[0]["chosen"] == 1


def test_a_typed_in_part_is_owned_by_the_next_episode(an, db):
    made = config(an, db)
    type_in(an, made, 1, "Main ASUS TUF B760M-PLUS WIFI", 2_760_000, 3_680_000)
    assert episode(an, made, 1).status_code == 201
    choose(an, db, made, 2, "CPU Intel i5 12400F", 2_350_000, 2_900_000)
    data = episode(an, made, 2).json()["sansale"]["episode"]
    assert [(o["slot"], o["price"], o["saved"]) for o in data["owned"]] == [("MAINBOARD", 2_760_000, 920_000)]


def test_a_typed_in_product_and_a_stock_one_replace_each_other(an, db):
    made = config(an, db)
    row = choose(an, db, made, 1, "Main ASUS TUF", 2_700_000, 3_400_000)
    typed = type_in(an, made, 1, "Main khác", 2_500_000, 3_400_000)
    assert typed["product"] is None and typed["manual"]["name"] == "Main khác"
    back = an.put(f"{CONFIGS}/{made['id']}/slots/1", json={"product_id": row.id}).json()["slots"][0]
    assert back["product"]["id"] == row.id and back["manual"] is None
    cleared = an.put(f"{CONFIGS}/{made['id']}/slots/1", json={"product_id": None}).json()["slots"][0]
    assert cleared["product"] is None and cleared["manual"] is None


def test_a_typed_in_product_needs_a_name_and_a_price_the_deal_must_be_under_the_reference(an, db):
    made = config(an, db)
    url = f"{CONFIGS}/{made['id']}/slots/1"
    assert an.put(url, json={"manual": {"name": " ", "price": 2_000_000}}).status_code == 422
    assert an.put(url, json={"manual": {"name": "Main", "price": 5}}).status_code == 422
    type_in(an, made, 1, "Main", 3_000_000, 3_000_000)
    refused = episode(an, made, 1)
    assert refused.status_code == 422, refused.text


def test_the_link_typed_with_a_part_goes_on_the_episode_and_a_bad_one_is_refused(an, db):
    made = config(an, db)
    url = f"{CONFIGS}/{made['id']}/slots/1"
    body = {"name": "Main ASUS TUF B760M", "price": 2_760_000, "url": "https://s.shopee.vn/abc123"}
    done = an.put(url, json={"manual": body, "reference_price": 3_680_000})
    assert done.json()["slots"][0]["manual"]["url"] == "https://s.shopee.vn/abc123"
    data = episode(an, made, 1).json()["sansale"]["episode"]
    assert data["buy_link"] == "https://s.shopee.vn/abc123"
    assert an.put(url, json={"manual": {**body, "url": "shopee.vn/abc"}}).status_code == 422
    plain = an.put(url, json={"manual": {**body, "url": ""}}).json()["slots"][0]["manual"]
    assert plain["url"] == ""
