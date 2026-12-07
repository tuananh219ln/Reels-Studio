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


def part(slot_part: str, name: str, **specs):
    slot = BuildpcSlot(position=SLOTS[buildpc_compat.SPEC_PARTS[slot_part]], part=slot_part, planned=20_000_000)
    kind = buildpc_compat.SPEC_PARTS[slot_part]
    row = AffiliateProduct(name=name, price=1_000_000, specs={"part": kind, **specs})
    return buildpc_compat.item(slot, row)


def status(me, *others) -> dict:
    return found(buildpc_compat.check(me, list(others)))


def test_a_card_chosen_before_a_case_that_is_too_short():
    card = part("GPU", "VGA RTX 4070", gpu_length_mm=330)
    short = part("CASE", "Case nhỏ", case_gpu_max_mm=300)
    assert status(short, card)["gpu_length"] == "warn"  # shown on the case, chosen second
    assert status(card, short)["gpu_length"] == "warn"
    assert status(part("CASE", "Case", case_gpu_max_mm=335), card)["gpu_length"] == "warn"  # under 10 mm left
    assert status(part("CASE", "Case", case_gpu_max_mm=400), card)["gpu_length"] == "ok"
    assert status(part("CASE", "Case"), card)["gpu_length"] == "unknown"


def test_board_cooler_and_radiator_against_the_case():
    case = part("CASE", "Case", case_boards=["mATX", "ITX"], case_cooler_max_mm=155, case_radiator_max_mm=240)
    assert status(part("MAINBOARD", "Main", board_size="ATX"), case)["board_case"] == "warn"
    assert status(part("COOLER", "Tản khí", cooler_height_mm=158), case)["cooler_height"] == "warn"
    assert status(part("COOLER", "Tản nước AIO", radiator_mm=360), case)["radiator"] == "warn"
    assert status(part("COOLER", "Tản nước AIO"), case)["radiator"] == "unknown"


def test_the_supply_against_what_the_card_asks_and_the_typed_draws():
    supply = part("PSU", "Nguồn 650W", psu_watt=650)
    card = part("GPU", "VGA", recommended_psu_w=650)
    assert status(supply, card)["psu_watt"] == "ok"
    hungry = part("GPU", "VGA", recommended_psu_w=600, tdp_w=400)
    chip = part("CPU", "CPU", tdp_w=125)
    assert status(supply, hungry, chip)["psu_watt"] == "warn"  # 125 + 400 + 150
    assert status(supply, part("GPU", "VGA"))["psu_watt"] == "unknown"


def test_a_kit_with_more_sticks_than_the_board_has_slots():
    board = part("MAINBOARD", "Main", ram_slots=2)
    assert status(part("RAM", "RAM", ram_sticks=4), board)["ram_slots"] == "warn"
    assert "ram_slots" not in status(part("RAM", "RAM", ram_sticks=2), part("MAINBOARD", "Main"))
    assert status(part("RAM", "RAM", ram_sticks=4), part("MAINBOARD", "Main"))["ram_slots"] == "unknown"


def test_the_episode_of_a_part_that_does_not_fit_says_so(an, db):  # noqa: F811
    config = make(an, db).json()
    url = f"{CONFIGS}/{config['id']}"
    board = product(db, _me(db), name=STOCK[515][0], price=2_500_000)
    memory = product(db, _me(db), name=STOCK[473][0], price=12_590_000)
    an.put(f"{url}/slots/1", json={"product_id": board.id})
    slot = an.put(f"{url}/slots/3", json={"product_id": memory.id, "reference_price": 13_000_000}).json()["slots"][2]
    video = an.post(
        "/api/videos",
        json={"topic": "", "kind": "sansale-buildpc", "slot_id": slot["id"], "display_name": "Trident Z5 DDR5"},
    ).json()
    state = an.get(f"/api/videos/{video['id']}").json()["sansale"]
    problems = state["problems"]
    compat = [p for p in problems if p["field"] == "compat"]
    assert [(p["id"], p["message"]) for p in compat] == [
        ("compat_ram_type", "RAM DDR5 không lắp được main DDR4 (tập 1).")
    ]
    # The scene page lists it under the product scene.
    assert [i["scene"] for i in state["issues"] if i["id"] == "compat_ram_type"] == ["product"]
