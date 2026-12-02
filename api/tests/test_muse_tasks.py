"""Tasks the director gives a member of a department (docs/decisions/2026-12-02-muse-tasks.md)."""

import pytest
from conftest import PASSWORD, client_for, login, make_user, make_video

from reels_api.models import Fanpage, MuseTask, User

URL = "/api/muse-tasks"
DEPARTMENTS = "/api/departments"


@pytest.fixture
def boss(client, db):
    user = make_user(db, email="giamdoc@doi.vn", name="Giám Đốc")
    user.is_director = True
    db.commit()
    login(client, "giamdoc@doi.vn")
    return client


@pytest.fixture
def team(boss, db):
    """A department with two members (an active password, so they can sign in); returns their ids."""
    department = boss.post(DEPARTMENTS, json={"name": "Phòng Muse"}).json()
    ids = []
    for n in (1, 2):
        added = boss.post(
            f"{DEPARTMENTS}/{department['id']}/members",
            json={"email": f"muse{n}@doi.vn", "name": f"Muse {n}", "password": PASSWORD},
        )
        ids.append(added.json()["members"][-1]["id"])
        db.get(User, ids[-1]).must_change_password = False
    db.commit()
    return ids


def as_member(boss, n):
    other = client_for(boss.app)
    login(other, f"muse{n}@doi.vn")
    return other


def test_only_the_director_gives_a_task(boss, team):
    muse = as_member(boss, 1)
    refused = muse.post(URL, json={"kind": "custom", "assignee_id": team[0], "body": "Làm gì đó"})
    assert refused.status_code == 403


def test_a_task_goes_to_a_member_of_a_department(boss, team, db):
    made = boss.post(URL, json={"kind": "make_videos", "assignee_id": team[0], "body": "Chủ đề rau", "count": 3})
    assert made.status_code == 201, made.json()
    task = made.json()
    assert (task["status"], task["count"], task["assignee"]["name"]) == ("pending", 3, "Muse 1")
    outsider = make_user(db, email="ngoai@doi.vn", name="Ngoài Phòng")
    refused = boss.post(URL, json={"kind": "custom", "assignee_id": outsider.id, "body": "x"})
    assert refused.status_code == 422


def test_a_task_needs_what_its_kind_needs(boss, team):
    assert boss.post(URL, json={"kind": "custom", "assignee_id": team[0]}).status_code == 422
    assert boss.post(URL, json={"kind": "lạ", "assignee_id": team[0], "body": "x"}).status_code == 422
    assert boss.post(URL, json={"kind": "fix_video", "assignee_id": team[0], "body": "x"}).status_code == 422
    assert (
        boss.post(URL, json={"kind": "make_videos", "assignee_id": team[0], "body": "x", "count": 99}).status_code
        == 422
    )
    assert boss.post(URL, json={"kind": "fill_footage", "assignee_id": team[0]}).status_code == 201


def test_the_page_must_be_the_assignees(boss, team, db):
    mine = Fanpage(page_id="1", name="Của muse 1", token_encrypted="x", token_tail="1", owner_id=team[0])
    theirs = Fanpage(page_id="2", name="Của muse 2", token_encrypted="x", token_tail="2", owner_id=team[1])
    db.add_all([mine, theirs])
    db.commit()
    ok = boss.post(URL, json={"kind": "make_videos", "assignee_id": team[0], "body": "x", "fanpage_id": mine.id})
    assert ok.json()["fanpage"]["name"] == "Của muse 1"
    wrong = boss.post(URL, json={"kind": "make_videos", "assignee_id": team[0], "body": "x", "fanpage_id": theirs.id})
    assert wrong.status_code == 422


def test_a_fix_goes_to_whoever_made_the_video(boss, team, db, storage):
    video = make_video(db, storage, db.get(User, team[1]))
    made = boss.post(URL, json={"kind": "fix_video", "video_id": video.id, "body": "Sửa chữ cảnh 2"})
    assert made.status_code == 201, made.json()
    assert made.json()["assignee"]["id"] == team[1]


def test_a_member_starts_and_finishes_only_their_own_task(boss, team):
    task = boss.post(URL, json={"kind": "custom", "assignee_id": team[0], "body": "Làm A"}).json()
    other = as_member(boss, 2)
    assert other.patch(f"{URL}/{task['id']}", json={"status": "doing"}).status_code == 404
    mine = as_member(boss, 1)
    assert mine.patch(f"{URL}/{task['id']}", json={"status": "doing"}).json()["status"] == "doing"
    assert mine.patch(f"{URL}/{task['id']}", json={"status": "doing"}).status_code == 409
    done = mine.patch(f"{URL}/{task['id']}", json={"status": "done", "result": "Đã làm xong 3 video"})
    assert (done.json()["status"], done.json()["result"]) == ("done", "Đã làm xong 3 video")
    assert mine.patch(f"{URL}/{task['id']}", json={"status": "done"}).status_code == 409


def test_only_the_director_cancels(boss, team):
    task = boss.post(URL, json={"kind": "custom", "assignee_id": team[0], "body": "Làm A"}).json()
    mine = as_member(boss, 1)
    assert mine.patch(f"{URL}/{task['id']}", json={"status": "cancelled"}).status_code == 403
    cancelled = boss.patch(f"{URL}/{task['id']}", json={"status": "cancelled"})
    assert cancelled.json()["status"] == "cancelled"
    assert mine.patch(f"{URL}/{task['id']}", json={"status": "doing"}).status_code == 409


def test_a_member_lists_only_their_tasks_and_the_director_all(boss, team):
    boss.post(URL, json={"kind": "custom", "assignee_id": team[0], "body": "Cho 1"})
    boss.post(URL, json={"kind": "custom", "assignee_id": team[1], "body": "Cho 2"})
    assert [t["body"] for t in as_member(boss, 1).get(URL).json()] == ["Cho 1"]
    assert len(boss.get(URL).json()) == 2
    assert [t["body"] for t in boss.get(URL, params={"assignee_id": team[1]}).json()] == ["Cho 2"]


def test_the_cards_count_each_members_tasks(boss, team):
    first = boss.post(URL, json={"kind": "custom", "assignee_id": team[0], "body": "A"}).json()
    boss.post(URL, json={"kind": "custom", "assignee_id": team[0], "body": "B"})
    as_member(boss, 1).patch(f"{URL}/{first['id']}", json={"status": "doing"})
    card = boss.get(DEPARTMENTS).json()["departments"][0]["members"][0]
    assert card["tasks"] == {"pending": 1, "doing": 1, "done": 0}


def test_removing_a_department_removes_its_tasks(boss, team, db):
    boss.post(URL, json={"kind": "custom", "assignee_id": team[0], "body": "A"})
    department_id = boss.get(DEPARTMENTS).json()["departments"][0]["id"]
    assert boss.delete(f"{DEPARTMENTS}/{department_id}").status_code == 200
    assert db.query(MuseTask).count() == 0


# --- Telegram ---


def test_a_new_task_is_told_to_the_assignee_on_telegram(boss, team, db, fakes, monkeypatch):
    from test_telegram import CHAT, TOKEN, link

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TOKEN)
    link(db, db.get(User, team[0]))
    made = boss.post(URL, json={"kind": "make_videos", "assignee_id": team[0], "body": "Chủ đề rau", "count": 2})
    assert made.status_code == 201
    sent = [m for m in fakes.telegram_sent("sendMessage") if m["chat_id"] == CHAT]
    assert len(sent) == 1 and "Việc mới" in sent[0]["text"] and "Chủ đề rau" in sent[0]["text"]


def test_a_muted_or_unlinked_member_is_not_messaged_and_the_task_still_exists(boss, team, db, fakes, monkeypatch):
    from test_telegram import TOKEN, link

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TOKEN)
    muted = db.get(User, team[0])
    link(db, muted)
    muted.telegram_muted = ["task"]
    db.commit()
    assert boss.post(URL, json={"kind": "custom", "assignee_id": team[0], "body": "A"}).status_code == 201
    assert boss.post(URL, json={"kind": "custom", "assignee_id": team[1], "body": "B"}).status_code == 201
    assert fakes.telegram_sent("sendMessage") == []
