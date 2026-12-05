"""A "Cấu hình" of the Build PC series (docs/decisions/2026-12-04-buildpc-config.md): eight parts in the handbook's order,
a product of the group's stock for each, and an episode a day made from a part."""

import pytest
from conftest import client_for, first_topic, login, make_user
from sqlalchemy import select
from test_affiliate_accounts import product
from test_buildpc import EPISODE

from reels_api import buildpc_config
from reels_api.models import BuildpcConfig, KnowledgeTopic, Scene, User, Video, VideoAffiliateProduct

CONFIGS = "/api/buildpc-configs"


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


def _me(db) -> User:
    return db.scalars(select(User)).first()


def make(an, db, **extra):
    body = {
        "name": "Cấu hình 1",
        "knowledge_topic_id": first_topic(db).id,
        "platform": "AMD AM5 · DDR5",
        "purpose": "Game + edit",
        "budget": 30_000_000,
        **extra,
    }
    return an.post(CONFIGS, json=body)


def test_a_configuration_has_eight_parts_in_the_handbook_order_and_shares(an, db):
    response = make(an, db)
    assert response.status_code == 201, response.text
    slots = response.json()["slots"]
    assert [s["label"] for s in slots] == ["Mainboard", "CPU", "RAM", "SSD", "Case", "VGA", "Nguồn", "Tản nhiệt"]
    assert [s["position"] for s in slots] == list(range(1, 9))
    by_label = {s["label"]: s["planned"] for s in slots}
    assert by_label["VGA"] == 11_400_000 and by_label["CPU"] == 4_800_000 and by_label["Mainboard"] == 3_000_000
    assert sum(by_label.values()) <= 30_000_000  # 4% stays as a reserve that no part holds
    assert all(s["product"] is None and s["video_id"] is None for s in slots)


def test_a_bad_configuration_is_refused(an, db):
    assert make(an, db, name=" ").status_code == 422
    assert make(an, db, budget=5).status_code == 422
    assert make(an, db, knowledge_topic_id=999_999).status_code == 422
    assert db.scalar(select(BuildpcConfig.id)) is None


def test_a_new_budget_plans_every_part_again(an, db):
    config = make(an, db).json()
    changed = an.patch(f"{CONFIGS}/{config['id']}", json={"budget": 20_000_000, "name": "Bộ 20 củ"}).json()
    assert changed["name"] == "Bộ 20 củ"
    assert {s["label"]: s["planned"] for s in changed["slots"]}["VGA"] == 7_600_000


def test_only_the_maker_changes_or_deletes_a_configuration(an, db):
    config = make(an, db).json()
    make_user(db, email="b@doi.vn", name="Bình")
    other = client_for(an.app)
    login(other, email="b@doi.vn")
    assert other.get(f"{CONFIGS}/{config['id']}").json()["can_edit"] is False
    assert other.patch(f"{CONFIGS}/{config['id']}", json={"name": "Của tôi"}).status_code == 403
    assert other.put(f"{CONFIGS}/{config['id']}/slots/1", json={"reference_price": 3_000_000}).status_code == 403
    assert other.delete(f"{CONFIGS}/{config['id']}").status_code == 403
    assert an.get(CONFIGS).json()[0]["name"] == "Cấu hình 1"
    assert an.delete(f"{CONFIGS}/{config['id']}").status_code == 200
    assert an.get(f"{CONFIGS}/{config['id']}").status_code == 404


def test_a_part_takes_a_product_of_the_group_once_and_a_reference_price(an, db):
    config = make(an, db).json()
    row = product(db, _me(db), name="Main ASUS")
    url = f"{CONFIGS}/{config['id']}/slots"
    done = an.put(f"{url}/1", json={"product_id": row.id, "reference_price": 3_400_000})
    assert done.status_code == 200, done.text
    first = done.json()["slots"][0]
    assert first["product"]["id"] == row.id and first["reference_price"] == 3_400_000
    assert an.put(f"{url}/2", json={"product_id": row.id}).json()["code"] == "product_in_config"
    assert an.put(f"{url}/2", json={"product_id": row.id + 999}).status_code == 404
    emptied = an.put(f"{url}/1", json={"product_id": None}).json()["slots"][0]
    assert emptied["product"] is None and emptied["reference_price"] == 3_400_000  # naming a field changes only it
    assert an.put(f"{url}/1", json={"reference_price": 5}).status_code == 422
    assert an.put(f"{url}/9", json={"reference_price": 3_000_000}).status_code == 404


def test_a_product_must_be_approved_and_of_the_configurations_group(an, db):
    config = make(an, db).json()
    url = f"{CONFIGS}/{config['id']}/slots/1"
    draft = product(db, _me(db), name="Chưa duyệt", status="draft")
    assert an.put(url, json={"product_id": draft.id}).json()["code"] == "product_not_approved"
    other = KnowledgeTopic(name="Nhóm khác", script_prompt="x")
    db.add(other)
    db.commit()
    elsewhere = product(db, _me(db), name="Nhóm khác")
    elsewhere.knowledge_topic_id = other.id
    db.commit()
    assert an.put(url, json={"product_id": elsewhere.id}).json()["code"] == "product_other_group"


def _ready(an, db):
    config = make(an, db).json()
    row = product(db, _me(db), name="Main ASUS", price=2_700_000)
    an.put(f"{CONFIGS}/{config['id']}/slots/2", json={"product_id": row.id, "reference_price": 3_400_000})
    slot = next(s for s in an.get(f"{CONFIGS}/{config['id']}").json()["slots"] if s["position"] == 2)
    return config, row, slot


def make_episode(an, slot_id, **extra):
    # The form's own number and part are not trusted: the part decides them.
    return an.post(
        "/api/videos",
        json={"topic": "", "video_mode": "buildpc", "episode": {**EPISODE, "episode": 1}, "slot_id": slot_id, **extra},
    )


def test_an_episode_made_from_a_part_takes_its_number_part_series_and_product(an, db):
    config, row, slot = _ready(an, db)
    response = make_episode(an, slot["id"])
    assert response.status_code == 201, response.text
    video = db.get(Video, response.json()["id"])
    assert video.knowledge_topic_id == config["knowledge_topic_id"]
    assert video.buildpc["episode"] == 2 and video.buildpc["part"] == "CPU"
    series = video.buildpc["series"]
    assert (series["total"], series["done"], series["next"]) == (8, 1, ["RAM", "SSD", "CASE"])
    assert series["budget"] == 30_000_000 and series["spent"] == 2_700_000  # only this episode's deal so far
    assert [c["label"] for c in series["items"]][:3] == ["MAINBOARD", "CPU", "RAM"]
    assert [c["price"] for c in series["items"]] == [None, 2_700_000] + [None] * 6
    assert (
        db.scalar(select(VideoAffiliateProduct.product_id).where(VideoAffiliateProduct.video_id == video.id)) == row.id
    )
    assert db.scalars(select(Scene).where(Scene.video_id == video.id)).first() is not None
    after = an.get(f"{CONFIGS}/{config['id']}").json()
    assert after["slots"][1]["video_id"] == video.id
    assert an.get(CONFIGS).json()[0]["made"] == 1


def test_a_part_makes_one_episode_until_its_video_is_deleted(an, db):
    _, _, slot = _ready(an, db)
    video_id = make_episode(an, slot["id"]).json()["id"]
    again = make_episode(an, slot["id"])
    assert again.status_code == 409 and again.json()["code"] == "slot_has_episode"
    assert an.delete(f"/api/videos/{video_id}").status_code == 200
    assert make_episode(an, slot["id"]).status_code == 201


def test_a_part_without_a_product_or_one_that_does_not_exist_makes_no_video(an, db):
    config = make(an, db).json()
    empty = config["slots"][0]
    refused = make_episode(an, empty["id"])
    assert refused.status_code == 409 and refused.json()["code"] == "slot_without_product"
    assert make_episode(an, 999_999).status_code == 404
    assert db.scalar(select(Video.id)) is None


def test_the_parts_match_the_scenes_the_video_draws():
    from reels_api.buildpc_scenes import PARTS

    assert sorted(key for key, _, _ in buildpc_config.PARTS) == sorted(PARTS)
    assert sum(share for _, _, share in buildpc_config.PARTS) == 96  # the other 4% is the reserve
