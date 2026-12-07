"""The compatibility warnings of a Build PC configuration (buildpc_compat.py): they say, they do not block."""

import pytest
from test_affiliate_accounts import product
from test_buildpc_config import CONFIGS, _me, an, make  # noqa: F401 fixtures
from test_product_specs import STOCK

from reels_api import buildpc_compat
from reels_api.models import AffiliateProduct, BuildpcSlot

PRICES = {473: 12_590_000}
SLOTS = {"main": 1, "cpu": 2, "ram": 3, "ssd": 4, "case": 5, "vga": 6, "psu": 7, "cooler": 8}


def item(number: int, planned: int = 5_000_000, price: int = 2_000_000, variant: str | None = None, name=None):
    part = STOCK[number][1]["part"] if number in STOCK else "cpu"
    slot_part = next(key for key, value in buildpc_compat.SPEC_PARTS.items() if value == part)
    slot = BuildpcSlot(position=SLOTS[part], part=slot_part, planned=planned)
    row = AffiliateProduct(name=name or STOCK[number][0], price=PRICES.get(number, price), specs={})
    return buildpc_compat.item(slot, row, variant)


def found(result: dict) -> dict:
    return {rule["code"]: rule["status"] for rule in result["rules"]}


def test_memory_against_a_ddr4_board():
    board = item(515)
    fits = buildpc_compat.check(item(474, planned=3_300_000), [board])
    assert fits["status"] == "ok" and found(fits) == {"ram_type": "ok", "budget": "ok"}
    for number in (473, 486):
        assert found(buildpc_compat.check(item(number, planned=3_300_000), [board]))["ram_type"] == "warn"
    dear = buildpc_compat.check(item(473, planned=3_300_000), [board])
    texts = [rule["message"] for rule in dear["rules"]]
    assert texts == [
        "RAM DDR5 không lắp được main DDR4 (tập 1).",
        "Vượt ngân sách dự kiến 3.300.000đ: 12.590.000đ (vượt 281%).",
    ]


def test_processor_and_board_both_ways():
    am5, am4 = item(498), item(503)
    assert found(buildpc_compat.check(am4, [am5]))["socket"] == "warn"
    # The board chosen after the processor says the same.
    later = buildpc_compat.check(am5, [am4])
    assert later["rules"][0]["message"] == "CPU socket AM4 (tập 2) không lắp được main AM5."


def test_a_variant_is_read_and_still_warned_about():
    result = buildpc_compat.check(item(469, variant="i5 14400F"), [item(515)])
    assert found(result) == {"socket": "ok", "variant": "warn", "budget": "ok"}
    assert "đúng phân loại i5 14400F" in result["rules"][1]["message"]


@pytest.mark.parametrize("variant", ["i5 14400F", "14400F"])
def test_a_newer_processor_on_an_older_board_may_need_a_bios(variant):
    assert found(buildpc_compat.check(item(469, variant=variant), [item(499)]))["bios"] == "warn"


def test_a_cooler_that_does_not_name_the_socket():
    assert found(buildpc_compat.check(item(493), [item(503)]))["cooler_socket"] == "warn"
    assert found(buildpc_compat.check(item(493), [item(515)]))["cooler_socket"] == "ok"


def test_a_side_that_does_not_say_is_unknown_not_fine():
    board = item(515, name="Mainboard Gigabyte B760M DS3H")
    result = buildpc_compat.check(item(474), [board])
    assert result["status"] == "unknown" and found(result)["ram_type"] == "unknown"


def test_the_list_the_part_and_the_episode(an, db):  # noqa: F811
    config = make(an, db).json()
    url = f"{CONFIGS}/{config['id']}"
    me = _me(db)
    board = product(db, me, name=STOCK[515][0], price=2_500_000)
    ddr5 = product(db, me, name=STOCK[486][0], price=3_000_000)
    ddr4 = product(db, me, name=STOCK[474][0], price=1_200_000)
    kit = product(db, me, name="Kingston Fury 16GB DDR4", price=3_200_000)
    an.put(f"{url}/slots/1", json={"product_id": board.id, "reference_price": 3_000_000})

    offered = an.get(f"{url}/slots/3/candidates").json()
    order = [row["product_id"] for row in offered if row["of_part"]]
    assert order == [kit.id, ddr4.id, ddr5.id]  # what fits first, nearest to the budget first

    asked = an.get(f"{url}/compat", params={"product_id": ddr5.id}).json()
    assert asked["position"] == 3 and asked["status"] == "warn"
    chosen = an.put(f"{url}/slots/3", json={"product_id": ddr5.id, "reference_price": 3_500_000}).json()
    assert chosen["slots"][2]["compat"]["status"] == "warn"
    assert [row["position"] for row in an.get(f"{url}/compat").json()["slots"]] == [1, 3]
    # A warning does not stop the episode.
    made = an.post(
        "/api/videos",
        json={
            "topic": "",
            "kind": "sansale-buildpc",
            "slot_id": chosen["slots"][2]["id"],
            "display_name": "Fury Beast DDR5",
        },
    )
    assert made.status_code == 201, made.text


def test_a_link_with_several_variants_needs_one_before_the_episode(an, db):  # noqa: F811
    config = make(an, db).json()
    url = f"{CONFIGS}/{config['id']}"
    cpu = product(db, _me(db), name=STOCK[469][0], price=3_000_000)
    slot = an.put(f"{url}/slots/2", json={"product_id": cpu.id, "reference_price": 3_500_000}).json()["slots"][1]
    assert slot["product"]["variants_ambiguous"] is True
    body = {"topic": "", "kind": "sansale-buildpc", "slot_id": slot["id"]}
    refused = an.post("/api/videos", json=body)
    assert refused.status_code == 409 and refused.json()["code"] == "slot_without_variant"
    kept = an.put(f"{url}/slots/2", json={"variant": "i5 14400F"}).json()["slots"][1]
    assert kept["variant"] == "i5 14400F"
    made = an.post("/api/videos", json=body)
    assert made.status_code == 201, made.text
    # Another product starts without the old one's variant.
    other = product(db, _me(db), name=STOCK[503][0])
    changed = an.put(f"{url}/slots/2", json={"product_id": other.id}).json()["slots"][1]
    assert changed["variant"] is None
