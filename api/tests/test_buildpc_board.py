"""The board of a Cấu hình in the video (docs/decisions/2026-12-04-buildpc-board.md): the progress scene draws the parts
that unlock and the money spent against the budget, and the last part ends with the whole PC summed up."""

import re

import pytest
from conftest import login, make_user
from sqlalchemy import select
from test_affiliate_accounts import product
from test_buildpc import EPISODE
from test_buildpc_config import CONFIGS, _me, make, make_episode

from reels_api import buildpc, buildpc_scenes, motion
from reels_api.models import Video
from reels_render.sounds import SOUNDS

LABELS = ["MAINBOARD", "CPU", "RAM", "SSD", "CASE", "VGA", "NGUỒN", "TẢN NHIỆT"]


def series(done: int, prices: dict[int, int], **extra) -> dict:
    """The series a configuration hands an episode: eight cells, the ones in `prices` (by position) already hunted."""
    items = [{"label": label, "price": prices.get(i)} for i, label in enumerate(LABELS)]
    return {"total": 8, "done": done, "next": ["RAM?", "SSD?"], "items": items, "budget": 30_000_000, **extra}


def episode(done: int, prices: dict[int, int], **extra) -> dict:
    return buildpc.check_episode({**EPISODE, "episode": done + 1, "series": series(done, prices, **extra)})


@pytest.fixture
def an(client, db):
    make_user(db)
    login(client)
    return client


BOARD_SCENES = [
    ("parts", episode(1, {})),
    ("progress", episode(1, {0: 3_000_000, 1: 4_800_000})),
    ("wrapup", episode(7, {i: 2_500_000 for i in range(8)}, reference_total=27_200_000)),
]


@pytest.mark.parametrize(("scene_id", "ep"), BOARD_SCENES)
def test_a_board_scene_passes_the_app_check_is_deterministic_and_has_its_sounds(scene_id, ep):
    markup = buildpc_scenes.build(scene_id, ep, 6.0)
    assert motion.check_markup(markup) == markup.strip()
    assert markup == buildpc_scenes.build(scene_id, ep, 6.0)
    assert f'id="bp{scene_id}"' in markup and "§" not in markup and "assets/photo.jpg" not in markup
    sounds = buildpc_scenes.sfx(scene_id, ep, 6.0)
    assert sounds and all(name in SOUNDS and 0 <= at < 5.9 for name, at in sounds)


def test_the_board_sums_the_cells_and_refuses_a_wrong_one():
    ep = episode(1, {0: 3_000_000, 1: 4_800_000})
    assert ep["series"]["spent"] == 7_800_000 and ep["series"]["budget"] == 30_000_000
    for bad in ({"items": [{"label": "CPU", "price": None}]}, {"items": [{"label": "", "price": 5000}] * 8}):
        with pytest.raises(Exception) as caught:
            buildpc.check_episode({**EPISODE, "series": {"total": 8, "done": 0, "next": [], **bad}})
        assert caught.value.status == 422
    assert "items" not in buildpc.check_episode({**EPISODE, "series": {"total": 8, "done": 0}})["series"]


def test_the_progress_scene_draws_the_unlocked_parts_the_money_spent_and_what_is_left():
    ep = episode(1, {0: 3_000_000, 1: 4_800_000})
    html = buildpc_scenes.build("progress", ep, 6.0)
    assert html.count('class="cell on"') == 2 and html.count('class="cell now"') == 0  # the one hunted now has a price
    assert "3.000.000đ" in html and "CHƯA SĂN" in html
    assert "2/8 LINH KIỆN · ĐÃ CHI" in html and "7.800.000đ" in html and "CÒN LẠI 22.200.000đ" in html
    assert "TẬP 03 SĂN GÌ?" in html
    over = buildpc_scenes.build("progress", episode(0, {0: 31_000_000}), 6.0)
    assert "VƯỢT NGÂN SÁCH 1.000.000đ" in over


def test_the_parts_scene_lights_the_part_of_this_episode_by_its_place():
    ep = episode(5, {})  # the sixth part, VGA: the board's name for it is not the scene's "GPU"
    html = buildpc_scenes.build("parts", ep, 4.0)
    assert html.count('class="card"') == 7 and html.count('class="card now"') == 1
    lit = re.search(r'class="card now"[^>]*>.*?<span class="nm">(.*?)</span>', html)
    assert lit and lit.group(1) == "VGA"  # the lit tile is the board's VGA


def test_the_board_tiles_show_an_icon_a_padlock_until_hunted_and_a_sale_flag_once_hunted():
    html = buildpc_scenes.build("progress", episode(2, {0: 3_000_000, 1: 4_800_000}), 6.0)
    assert html.count('<svg class="ic"') == 8  # every part has its line icon
    assert (
        html.count('<b class="sale">SALE</b>') == 2 and html.count('class="lock"') == 5
    )  # two hunted, one lit, five locked
    assert html.count('style="opacity:.4"') == 5  # the five parts not hunted yet are dimmed
    assert html.count('<i class="pulse">') == 1 and 'class="cell now"' in html  # the part of this episode blinks
    parts = buildpc_scenes.build("parts", episode(1, {0: 3_000_000}), 4.0)
    assert parts.count('<b class="sale">SALE</b>') == 1 and parts.count('class="lock"') == 6
    assert parts.count('<svg class="ic"') == 8


def test_a_part_the_board_names_by_its_own_word_gets_the_icon_of_the_scene_word():
    for name, same in (("VGA", "GPU"), ("NGUỒN", "PSU"), ("TẢN NHIỆT", "COOLER")):
        assert buildpc_scenes.ICON_OF[name] == same and same in buildpc_scenes.ICONS
    assert set(buildpc_scenes.ICONS) == set(buildpc_scenes.PARTS)


def test_the_narration_of_the_progress_says_what_was_spent_and_what_is_left():
    plan = {s["id"]: s for s in buildpc.scene_plan(episode(1, {0: 3_000_000, 1: 4_800_000}))}
    assert "Đã chi" in plan["progress"]["voice"] and "còn lại" in plan["progress"]["voice"]
    assert "wrapup" not in plan
    over = {s["id"]: s for s in buildpc.scene_plan(episode(0, {0: 31_000_000}))}
    assert "vượt ngân sách" in over["progress"]["voice"]


def test_the_last_part_ends_with_the_wrap_up_instead_of_the_progress():
    prices = {i: 2_500_000 for i in range(8)}
    ep = episode(7, prices, reference_total=27_200_000)
    assert buildpc.is_finale(ep) and not buildpc.is_finale(episode(6, {}))
    plan = buildpc.scene_plan(ep)
    assert plan[-1]["id"] == "wrapup" and "progress" not in [s["id"] for s in plan]
    voice = plan[-1]["voice"]
    assert "đủ 8 món" in voice and "tiết kiệm" in voice and "Mùa sau" in voice
    html = buildpc_scenes.build("wrapup", ep, 12.0)
    assert "BỘ PC HOÀN THÀNH" in html and "20.000.000đ" in html  # 8 x 2.5 million
    assert "MUA LẺ THƯỜNG 27.200.000đ" in html and "TIẾT KIỆM 7.200.000đ" in html
    assert buildpc_scenes.sfx("wrapup", ep, 12.0)
    without = buildpc_scenes.build("wrapup", episode(7, prices), 12.0)  # no reference total: no saving is claimed
    assert "TIẾT KIỆM" not in without


def test_a_whole_season_hands_each_episode_the_money_spent_before_it(an, db):
    config = make(an, db).json()
    for position in range(1, 9):
        row = product(db, _me(db), name=f"Món {position}", price=2_000_000)
        an.put(
            f"{CONFIGS}/{config['id']}/slots/{position}",
            json={"product_id": row.id, "reference_price": 3_400_000},
        )
    slots = an.get(f"{CONFIGS}/{config['id']}").json()["slots"]
    for number, slot in enumerate(slots, start=1):
        assert make_episode(an, slot["id"]).status_code == 201
        video = db.scalars(select(Video).order_by(Video.id.desc())).first()
        assert video.buildpc["series"]["spent"] == 2_700_000 * number
        assert video.buildpc["scenes"][-1]["id"] == ("wrapup" if number == 8 else "progress")
    last = video.buildpc["series"]
    assert last["reference_total"] == 8 * 3_400_000 and all(c["price"] for c in last["items"])
