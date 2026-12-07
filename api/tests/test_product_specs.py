"""The "Thông số linh kiện" read from a product's name (product_specs.py), checked against names in the team's stock."""

import pytest
from test_affiliate import URL, add, an, body, me  # noqa: F401 fixtures

from reels_api import product_specs
from reels_api.models import AffiliateProduct


def board(socket="LGA1700", ram_type="DDR4", size="mATX") -> dict:
    return {"part": "main", "socket": socket, "ram_type": ram_type, "board_size": size}


STOCK = {
    515: ("Mainboard Asrock B760M Pro/Rs DDR4", board()),
    497: ("ASUS TUF GAMING B760M-PLUS WIFI D4, SK LGA 1700, 4xDDR4", board()),
    498: ("MSI PRO A620M-E (AMD AM5/m-ATX/DDR5)", board("AM5", "DDR5")),
    499: ("MSI PRO H610M-E DDR4", board()),
    466: ("ASUS TUF GAMING B650M-E DDR5", board("AM5", "DDR5")),
    474: ("RAM Kingston FURY Beast 16GB DDR4 Bus 3200MHz", {"part": "ram", "ram_type": "DDR4"}),
    473: ("G.Skill Trident Z5 Neo RGB 32GB DDR5-6000", {"part": "ram", "ram_type": "DDR5"}),
    486: (
        "Kingston FURY Beast Black EXPO DDR5 6000MHz Kit 32GB (2x16GB)",
        {"part": "ram", "ram_type": "DDR5", "ram_sticks": 2},
    ),
    503: ("CPU AMD Ryzen 7 5700X", {"part": "cpu", "socket": "AM4"}),
    469: (
        "CPU Intel Core I5 12400F | 13400F | 14400F | 13500 | 14600KF | i3 12100F",
        {"part": "cpu", "socket": "LGA1700", "variants_ambiguous": True},
    ),
    478: ("Nguồn MSI MAG A650BN 650W | A750BN PCIE5 750W", {"part": "psu", "variants_ambiguous": True}),
    480: ("Case Xigmatek Cloud M DGT 3F M-ATX", {"part": "case", "case_boards": ["mATX", "ITX"]}),
    493: (
        "Tản khí ID-Cooling SE-214-XT ARGB, hỗ trợ socket 1700",
        {"part": "cooler", "socket": ["LGA1700"]},
    ),
}


@pytest.mark.parametrize(("name", "expected"), STOCK.values(), ids=[str(key) for key in STOCK])
def test_the_names_in_the_stock(name, expected):
    assert product_specs.read(name) == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Tản nhiệt CPU Thermalright PA120 LGA1700/1851/AM4/AM5", ("cooler", ["LGA1700", "LGA1851", "AM4", "AM5"])),
        ("CPU Intel Core Ultra 5 245K", ("cpu", "LGA1851")),
        ("CPU AMD Ryzen 5 9600X", ("cpu", "AM5")),
        ("Bo mạch chủ MSI Z790 Tomahawk, 4 khe RAM DDR5", ("main", "LGA1700")),
    ],
)
def test_part_and_socket(name, expected):
    found = product_specs.read(name)
    assert (found["part"], found["socket"]) == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Nguồn Cooler Master 550W Bronze", {"part": "psu", "psu_watt": 550}),
        ("Vỏ case Montech Air 100 ATX", {"part": "case", "case_boards": ["ATX", "mATX", "ITX"]}),
        ("RAM Corsair 8GB/16GB DDR4", {"part": "ram", "ram_type": "DDR4", "variants_ambiguous": True}),
        # "|" between marketing words, and one model: not several variants.
        ("CPU Intel Core i5 14400F | Chính hãng | BH 36 tháng", {"part": "cpu", "socket": "LGA1700"}),
        # A board that does not say its memory leaves it empty, never guessed.
        ("Mainboard Gigabyte B760M DS3H", {"part": "main", "socket": "LGA1700", "board_size": "mATX"}),
        ("Vừng đen rang nguồn gốc Hà Giang", {}),
    ],
)
def test_other_names(name, expected):
    assert product_specs.read(name) == expected


def test_reading_again_keeps_what_was_typed(an, db):  # noqa: F811
    product = add(an, db, name="Mainboard MSI PRO H610M-E DDR4")
    assert product["specs"]["ram_type"] == "DDR4"
    assert product["specs"]["source"]["ram_type"] == "name"

    row = db.get(AffiliateProduct, product["id"])
    typed = {**row.specs, "ram_type": "DDR5", "ram_slots": 2}
    typed["source"] = {**row.specs["source"], "ram_type": "manual", "ram_slots": "mcp"}
    typed["source_url"] = {"ram_slots": "https://example.com/h610"}
    row.specs = typed
    db.commit()

    renamed = an.put(f"{URL}/{product['id']}", json=body(db, name="Mainboard ASRock B650M DDR4")).json()["specs"]
    assert (renamed["socket"], renamed["ram_type"], renamed["ram_slots"]) == ("AM5", "DDR5", 2)
    assert renamed["source"]["ram_type"] == "manual"
    assert renamed["source_url"] == {"ram_slots": "https://example.com/h610"}


def test_a_new_name_drops_what_the_old_one_said(an, db):  # noqa: F811
    product = add(an, db, name="RAM Kingston 32GB (2x16GB) DDR5")
    renamed = an.put(f"{URL}/{product['id']}", json=body(db, name="Vừng đen rang")).json()
    assert renamed["specs"] == {}


def test_typed_fields_stay_when_the_name_is_read_again(an, db):  # noqa: F811
    product = add(an, db, name="Mainboard MSI PRO H610M-E DDR4")
    url = f"{URL}/{product['id']}/specs"
    typed = an.patch(url, json={"fields": {"ram_type": "DDR5", "ram_slots": 2}, "source_url": "https://msi.com/h610"})
    assert typed.status_code == 200, typed.text
    again = an.post(f"{url}/read").json()
    assert again["specs"]["ram_type"] == "DDR5" and again["specs"]["source"]["ram_type"] == "manual"
    assert again["specs"]["source_url"]["ram_slots"] == "https://msi.com/h610"
    assert again["status"] == product["status"]
    # Cleared, the field is the name's again.
    cleared = an.patch(url, json={"fields": {"ram_type": None}}).json()["specs"]
    assert (cleared["ram_type"], cleared["source"]["ram_type"]) == ("DDR4", "name")


@pytest.mark.parametrize(
    "fields",
    [{"socket": "AM3"}, {"gpu_length_mm": "280"}, {"psu_watt": 5}, {"case_boards": []}, {"colour": "black"}],
)
def test_a_wrong_value_is_refused(an, db, fields):  # noqa: F811
    product = add(an, db, name="Mainboard MSI PRO H610M-E DDR4")
    refused = an.patch(f"{URL}/{product['id']}/specs", json={"fields": fields})
    assert refused.status_code == 422 and refused.json()["code"] == "invalid_specs"


def test_a_coolers_socket_is_a_list():
    specs = product_specs.written({}, "Tản khí SE-214", {"socket": "AM5"}, "manual")
    assert specs["socket"] == ["AM5"] and specs["part"] == "cooler"
