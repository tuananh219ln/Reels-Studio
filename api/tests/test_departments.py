"""Departments: the director runs one, each member has at most two Pages (docs/decisions/2026-12-02-departments.md)."""

from datetime import UTC, datetime, timedelta

import pytest
from conftest import PASSWORD, client_for, login, make_user, make_video
from test_article_posts import add_product
from test_page_queue import queue_item

from reels_api.models import (
    AffiliateAccount,
    Channel,
    EditLog,
    Fanpage,
    PageQueueItem,
    Publication,
    User,
    VideoAffiliateProduct,
)

URL = "/api/departments"
DEPARTMENTS_URL = URL


@pytest.fixture
def director(db):
    user = make_user(db, email="giamdoc@doi.vn", name="Giám Đốc")
    user.is_director = True
    db.commit()
    return user


@pytest.fixture
def boss(client, director):
    login(client, "giamdoc@doi.vn")
    return client


def page(db, page_id, name, owner=None):
    row = Fanpage(
        page_id=page_id, name=name, token_encrypted="x", token_tail="1234", owner_id=owner.id if owner else None
    )
    db.add(row)
    db.commit()
    return row


def make_department(boss, name="Phòng Muse"):
    made = boss.post(URL, json={"name": name})
    assert made.status_code == 201, made.json()
    return made.json()


def new_muse(boss, department_id, n=1):
    added = boss.post(
        f"{URL}/{department_id}/members",
        json={"email": f"muse{n}@doi.vn", "name": f"Muse {n}", "password": PASSWORD},
    )
    assert added.status_code == 201, added.json()
    return added.json()["members"][-1]["id"]


def test_only_the_director_makes_a_department(client, db):
    make_user(db)
    login(client)
    assert client.post(URL, json={"name": "Phòng Muse"}).status_code == 403


def test_me_says_who_is_the_director(boss):
    assert boss.get("/api/me").json()["is_director"] is True


def test_the_director_adds_members_new_and_existing(boss, db):
    department = make_department(boss)
    first = new_muse(boss, department["id"])
    assert db.get(User, first).must_change_password is True
    other = make_user(db, email="co@doi.vn", name="Có Sẵn")
    added = boss.post(f"{URL}/{department['id']}/members", json={"user_id": other.id})
    assert added.status_code == 201
    assert [m["name"] for m in added.json()["members"]] == ["Muse 1", "Có Sẵn"]


def test_a_member_belongs_to_one_department_only(boss, db):
    one = make_department(boss, "Một")
    two = make_department(boss, "Hai")
    member = new_muse(boss, one["id"])
    again = boss.post(f"{URL}/{two['id']}/members", json={"user_id": member})
    assert again.status_code == 409
    assert again.json()["code"] == "in_other_department"
    same = boss.post(f"{URL}/{one['id']}/members", json={"user_id": member})
    assert same.json()["code"] == "already_member"


def test_a_member_takes_two_pages_and_no_more(boss, db):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    pages = [page(db, f"10{n}", f"Page {n}") for n in range(3)]
    for row in pages[:2]:
        given = boss.post(f"{URL}/{department['id']}/members/{member}/pages", json={"fanpage_id": row.id})
        assert given.status_code == 200, given.json()
    third = boss.post(f"{URL}/{department['id']}/members/{member}/pages", json={"fanpage_id": pages[2].id})
    assert third.status_code == 409
    assert third.json()["code"] == "page_limit"
    card = boss.get(URL).json()["departments"][0]["members"][0]
    assert [p["name"] for p in card["pages"]] == ["Page 0", "Page 1"]


def test_claiming_a_page_respects_the_limit_for_a_member_of_a_department(boss, db):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    user = db.get(User, member)
    page(db, "201", "Của muse A", owner=user)
    page(db, "202", "Của muse B", owner=user)
    free = page(db, "203", "Chưa có chủ")
    muse = client_for(boss.app)
    user.must_change_password = False
    db.commit()
    login(muse, "muse1@doi.vn")
    refused = muse.post(f"/api/fanpages/{free.id}/owner")
    assert refused.status_code == 409
    assert refused.json()["code"] == "page_limit"


def test_a_member_of_no_department_is_not_limited(client, db):
    me = make_user(db)
    for n in range(3):
        page(db, f"30{n}", f"P{n}", owner=me)
    free = page(db, "309", "Chưa có chủ")
    login(client)
    assert client.post(f"/api/fanpages/{free.id}/owner").status_code == 200


def test_a_page_that_has_an_owner_is_not_moved(boss, db):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    owner = make_user(db, email="khac@doi.vn", name="Chủ Cũ")
    owned = page(db, "401", "Có chủ", owner=owner)
    given = boss.post(f"{URL}/{department['id']}/members/{member}/pages", json={"fanpage_id": owned.id})
    assert given.status_code == 409
    assert given.json()["code"] == "page_has_owner"


def test_a_member_sees_only_their_own_card(boss, db):
    department = make_department(boss)
    first = new_muse(boss, department["id"], 1)
    new_muse(boss, department["id"], 2)
    for email in ("muse1@doi.vn", "muse2@doi.vn"):
        db.query(User).filter_by(email=email).one().must_change_password = False
    db.commit()
    muse = client_for(boss.app)
    login(muse, "muse1@doi.vn")
    seen = muse.get(URL).json()
    assert seen["is_director"] is False
    assert [m["id"] for m in seen["departments"][0]["members"]] == [first]
    assert muse.post(f"{URL}/{department['id']}/members", json={"user_id": first}).status_code == 403
    assert len(boss.get(URL).json()["departments"][0]["members"]) == 2


def test_removing_a_member_and_deleting_a_department_keep_the_pages(boss, db):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    row = page(db, "501", "Giữ lại")
    boss.post(f"{URL}/{department['id']}/members/{member}/pages", json={"fanpage_id": row.id})
    removed = boss.delete(f"{URL}/{department['id']}/members/{member}")
    assert removed.json()["members"] == []
    assert db.get(User, member).department_id is None
    assert db.get(Fanpage, row.id).owner_id == member
    assert boss.delete(f"{URL}/{department['id']}").status_code == 200
    assert boss.get(URL).json()["departments"] == []


def test_the_card_counts_the_members_videos(boss, db, storage):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    make_video(db, storage, db.get(User, member))
    card = boss.get(URL).json()["departments"][0]["members"][0]
    assert card["videos"]["made"] == 1


# --- Connection names (migration 0155) ---


def a_connection(db, user, label="", used=None):
    from datetime import UTC, datetime, timedelta

    from reels_api.models import McpClient, McpConnection, Session
    from reels_api.security import hash_session_token

    session = Session(
        user_id=user.id,
        token_hash=hash_session_token(f"s-{user.id}-{label}"),
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    client = db.get(McpClient, "muse-test") or McpClient(
        id="muse-test", redirect_uri="https://agent.meta.ai/api/hatch/oauth/callback"
    )
    db.add_all([session, client])
    db.flush()
    row = McpConnection(
        session_id=session.id,
        client_id=client.id,
        scopes="reels:read",
        resource="https://x",
        access_hash=hash_session_token(f"a-{user.id}-{label}"),
        refresh_hash=hash_session_token(f"r-{user.id}-{label}"),
        access_expires_at=datetime.now(UTC) + timedelta(hours=1),
        expires_at=datetime.now(UTC) + timedelta(days=30),
        label=label,
        last_used_at=used,
    )
    db.add(row)
    db.commit()
    return row


def test_a_card_lists_the_members_connections_and_the_director_renames_one(boss, db):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    row = a_connection(db, db.get(User, member))
    card = boss.get(URL).json()["departments"][0]["members"][0]
    assert card["connections"] == [
        {
            "id": row.id,
            "app": "Muse",
            "label": "",
            "expires_at": card["connections"][0]["expires_at"],
            "last_used_at": None,
        }
    ]
    renamed = boss.patch(
        f"{URL}/{department['id']}/members/{member}/connections/{row.id}", json={"label": "  Muse   1  "}
    )
    assert renamed.status_code == 200
    assert renamed.json()["members"][0]["connections"][0]["label"] == "Muse 1"


def test_the_director_cannot_rename_a_connection_of_someone_else(boss, db):
    department = make_department(boss)
    first = new_muse(boss, department["id"], 1)
    second = new_muse(boss, department["id"], 2)
    row = a_connection(db, db.get(User, second))
    refused = boss.patch(f"{URL}/{department['id']}/members/{first}/connections/{row.id}", json={"label": "Lạ"})
    assert refused.status_code == 404


# The director moves his own Pages (docs/decisions/2026-12-02-director-moves-pages.md)


def give(boss, department, member, row):
    return boss.post(f"{URL}/{department['id']}/members/{member}/pages", json={"fanpage_id": row.id})


def recall(boss, department, member, row):
    return boss.delete(f"{URL}/{department['id']}/members/{member}/pages/{row.id}")


def test_the_director_gives_a_page_of_his_own_and_its_setup_stays(boss, db, director):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    row = page(db, "601", "Của giám đốc", owner=director)
    row.post_times, row.instagram_user_id, row.aff_settings = ["08:00", "20:00"], "ig1", {"delay": 60}
    shopee = AffiliateAccount(platform="shopee", owner_id=director.id, name="Shopee GĐ")
    tiktok = AffiliateAccount(platform="tiktok", owner_id=director.id, name="TikTok GĐ")
    channel = Channel(platform="youtube", handle="@gd", name="Kênh GĐ", url="u", created_by_id=director.id)
    db.add_all([shopee, tiktok, channel])
    db.commit()
    row.shopee_account_id, row.tiktok_account_id, row.youtube_channel_id = shopee.id, tiktok.id, channel.id
    row.youtube_auto = True
    db.commit()
    given = give(boss, department, member, row)
    assert given.status_code == 200, given.json()
    assert [p["name"] for p in given.json()["members"][0]["pages"]] == ["Của giám đốc"]
    db.refresh(row)
    assert row.owner_id == member
    # A muse's Page carries the director's stock and accounts (director-owns-muse-pages), so they stay with the token,
    # times, comment settings and Instagram link.
    assert (row.shopee_account_id, row.tiktok_account_id, row.youtube_channel_id, row.youtube_auto) == (
        shopee.id,
        tiktok.id,
        channel.id,
        True,
    )
    assert (row.post_times, row.instagram_user_id, row.aff_settings) == (["08:00", "20:00"], "ig1", {"delay": 60})
    assert row.token_tail == "1234"
    entry = db.query(EditLog).filter_by(entity_type="fanpage", entity_id=row.id).one()
    assert entry.user_id == director.id
    assert entry.changes == {"owner": {"old": "Giám Đốc", "new": "Muse 1"}}


def test_the_director_still_gives_a_page_nobody_owns_and_it_is_logged(boss, db):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    free = page(db, "602", "Chưa có chủ")
    assert give(boss, department, member, free).status_code == 200
    entry = db.query(EditLog).filter_by(entity_type="fanpage", entity_id=free.id).one()
    assert entry.changes == {"owner": {"old": None, "new": "Muse 1"}}


def test_the_limit_of_two_holds_for_the_directors_own_pages_too(boss, db, director):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    pages = [page(db, f"61{n}", f"GĐ {n}", owner=director) for n in range(3)]
    assert [give(boss, department, member, row).status_code for row in pages] == [200, 200, 409]
    assert give(boss, department, member, pages[2]).json()["code"] == "page_limit"
    assert db.get(Fanpage, pages[2].id).owner_id == director.id


def test_a_page_of_another_member_is_recalled_before_it_is_given(boss, db):
    department = make_department(boss)
    first, second = new_muse(boss, department["id"], 1), new_muse(boss, department["id"], 2)
    row = page(db, "621", "Của Muse 1")
    assert give(boss, department, first, row).status_code == 200
    refused = give(boss, department, second, row)
    assert refused.status_code == 409 and refused.json()["code"] == "page_has_owner"
    assert recall(boss, department, second, row).json()["code"] == "page_not_of_member"
    assert recall(boss, department, first, row).status_code == 200
    assert give(boss, department, second, row).status_code == 200


def move(boss, department, holder, row, to):
    return boss.post(f"{URL}/{department['id']}/members/{holder}/pages/{row.id}/move", json={"to_user_id": to})


def test_a_page_moves_straight_from_one_member_to_another_and_is_logged_once(boss, db, director):
    department = make_department(boss)
    first, second = new_muse(boss, department["id"], 1), new_muse(boss, department["id"], 2)
    row = page(db, "671", "Đi thẳng", owner=director)
    row.post_times, row.instagram_user_id = ["09:00"], "ig9"
    db.commit()
    assert give(boss, department, first, row).status_code == 200
    moved = move(boss, department, first, row, second)
    assert moved.status_code == 200, moved.json()
    members = {m["id"]: m for m in moved.json()["members"]}
    assert members[first]["pages"] == [] and [p["name"] for p in members[second]["pages"]] == ["Đi thẳng"]
    db.refresh(row)
    assert (row.owner_id, row.post_times, row.instagram_user_id) == (second, ["09:00"], "ig9")
    entries = db.query(EditLog).filter_by(entity_type="fanpage", entity_id=row.id).order_by(EditLog.id).all()
    assert entries[-1].user_id == director.id
    assert entries[-1].changes == {"owner": {"old": "Muse 1", "new": "Muse 2"}}
    assert len(entries) == 2  # the give, then one entry for the move


def test_a_move_keeps_the_limit_the_owner_and_the_department(boss, db, director):
    department = make_department(boss)
    first, second = new_muse(boss, department["id"], 1), new_muse(boss, department["id"], 2)
    full = [page(db, f"68{n}", f"Đầy {n}", owner=director) for n in range(2)]
    for row in full:
        assert give(boss, department, second, row).status_code == 200
    mine = page(db, "690", "Của Muse 1", owner=director)
    assert give(boss, department, first, mine).status_code == 200
    refused = move(boss, department, first, mine, second)
    assert refused.status_code == 409 and refused.json()["code"] == "page_limit"
    db.expire_all()  # the API changed rows this session had loaded
    assert db.get(Fanpage, mine.id).owner_id == first
    assert move(boss, department, second, mine, first).json()["code"] == "page_not_of_member"
    assert move(boss, department, first, mine, first).json()["code"] == "same_member"
    stranger = make_user(db, email="la@doi.vn", name="Người Lạ")
    assert move(boss, department, first, mine, stranger.id).json()["code"] == "member_not_found"
    db.expire_all()
    assert db.get(Fanpage, mine.id).owner_id == first


def test_only_the_director_moves_a_page_and_the_confirmation_names_both_members(boss, db, director):
    department = make_department(boss)
    first, second = new_muse(boss, department["id"], 1), new_muse(boss, department["id"], 2)
    row = page(db, "691", "Chuyển", owner=director)
    assert give(boss, department, first, row).status_code == 200
    seen = boss.get(f"{URL}/{department['id']}/members/{first}/pages/{row.id}/handover?to={second}").json()
    assert (seen["page"], seen["from"], seen["to"]) == ("Chuyển", "Muse 1", "Muse 2")
    db.expire_all()
    assert db.get(Fanpage, row.id).owner_id == first  # reading the confirmation moves nothing
    db.get(User, first).must_change_password = False
    db.commit()
    muse = client_for(boss.app)
    login(muse, "muse1@doi.vn")
    assert move(muse, department, first, row, second).status_code == 403
    db.expire_all()
    assert db.get(Fanpage, row.id).owner_id == first


def test_recalling_gives_the_page_back_and_keeps_its_posts_and_queue(boss, db, director, storage):
    department = make_department(boss)
    member_id = new_muse(boss, department["id"])
    member = db.get(User, member_id)
    row = page(db, "631", "Page giao đi", owner=director)
    video = make_video(db, storage, director, scene_count=1)
    post = Publication(
        video_id=video.id,
        platform="facebook",
        fanpage_id=row.id,
        status="scheduled",
        scheduled_at=datetime.now(UTC) + timedelta(hours=5),
        created_by_id=director.id,
    )
    db.add(post)
    queued = make_video(db, storage, director, scene_count=1)
    item = queue_item(db, row, queued, director)
    db.commit()
    assert give(boss, department, member_id, row).status_code == 200
    back = recall(boss, department, member_id, row)
    assert back.status_code == 200 and back.json()["members"][0]["pages"] == []
    db.refresh(row)
    assert row.owner_id == director.id
    db.refresh(post)
    assert (post.status, post.fanpage_id) == ("scheduled", row.id) and post.created_by_id == director.id
    assert db.get(PageQueueItem, item.id).fanpage_id == row.id
    entries = db.query(EditLog).filter_by(entity_type="fanpage", entity_id=row.id).order_by(EditLog.id).all()
    assert [e.changes["owner"] for e in entries] == [
        {"old": "Giám Đốc", "new": member.name},
        {"old": member.name, "new": "Giám Đốc"},
    ]


def test_only_the_director_gives_or_recalls_a_page(boss, db, director):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    row = page(db, "641", "Của giám đốc", owner=director)
    assert give(boss, department, member, row).status_code == 200
    muse = client_for(boss.app)
    db.get(User, member).must_change_password = False
    db.commit()
    login(muse, "muse1@doi.vn")
    own = f"{URL}/{department['id']}/members/{member}/pages"
    assert muse.post(own, json={"fanpage_id": row.id}).status_code == 403
    assert muse.delete(f"{own}/{row.id}").status_code == 403
    assert muse.get(f"{own}/{row.id}/handover").status_code == 403
    assert db.get(Fanpage, row.id).owner_id == member


def test_pages_go_only_to_members_of_the_directors_department(boss, db, director):
    department = make_department(boss)
    other = make_user(db, email="ngoai@doi.vn", name="Người Ngoài")
    row = page(db, "651", "Của giám đốc", owner=director)
    refused = give(boss, department, other.id, row)
    assert refused.status_code == 404 and refused.json()["code"] == "member_not_found"
    assert db.get(Fanpage, row.id).owner_id == director.id
    outside = page(db, "652", "Của người ngoài", owner=other)
    member = new_muse(boss, department["id"])
    assert recall(boss, department, member, outside).status_code == 409
    assert db.get(Fanpage, outside.id).owner_id == other.id


def test_the_confirmation_lists_what_stays_what_goes_and_the_products_that_no_longer_fit(boss, db, director, storage):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    row = page(db, "661", "Page giao đi", owner=director)
    row.tiktok_account_id = db_add(db, AffiliateAccount(platform="tiktok", owner_id=director.id, name="TikTok GĐ"))
    video = make_video(db, storage, director, scene_count=1)
    outsider = make_user(db, email="ngoai2@doi.vn", name="Người Ngoài")
    mine, theirs = add_product(db, director, "Đệm của giám đốc"), add_product(db, outsider, "Gối của người ngoài")
    db.add_all(
        [
            VideoAffiliateProduct(video_id=video.id, product_id=mine.id),
            Publication(
                video_id=video.id,
                platform="facebook",
                fanpage_id=row.id,
                status="scheduled",
                scheduled_at=datetime.now(UTC) + timedelta(hours=5),
                created_by_id=director.id,
            ),
        ]
    )
    queued = make_video(db, storage, director, scene_count=1)
    queue_item(db, row, queued, director)
    db.add(VideoAffiliateProduct(video_id=queued.id, product_id=theirs.id))
    db.commit()
    seen = boss.get(f"{URL}/{department['id']}/members/{member}/pages/{row.id}/handover").json()
    assert (seen["page"], seen["from"], seen["to"]) == ("Page giao đi", "Giám Đốc", "Muse 1")
    # The director's accounts stay on a muse's Page, so nothing is cleared; his product still fits, a stranger's does not.
    assert (seen["scheduled"], seen["queued"], seen["cleared"]) == (1, 1, [])
    assert seen["affected_total"] == 1
    assert seen["affected"][0]["id"] == queued.id and seen["affected"][0]["products"] == ["Gối của người ngoài"]
    assert db.get(Fanpage, row.id).owner_id == director.id


def db_add(db, row) -> int:
    db.add(row)
    db.commit()
    return row.id


# --- The department chart (migration 0157, docs/decisions/2026-12-02-muse-org-chart.md) ---


def test_the_chart_has_the_director_the_seats_and_the_totals(boss, db, director, storage):
    department = make_department(boss)
    first = new_muse(boss, department["id"], 1)
    second = new_muse(boss, department["id"], 2)
    page(db, "801", "Page của giám đốc", owner=director)
    page(db, "802", "Page đã giao", owner=db.get(User, first))
    page(db, "803", "Page ngừng dùng", owner=director).active = False
    a_connection(db, db.get(User, first), "Muse 1")
    expired = a_connection(db, db.get(User, second), "Muse 2")
    expired.expires_at = datetime.now(UTC) - timedelta(days=1)
    a_connection(db, director, "Nàng thơ of Looper")
    for owner, days in ((director, 1), (db.get(User, first), 2), (db.get(User, first), 9)):
        video = make_video(db, storage, owner, scene_count=1)
        db.add(
            Publication(
                video_id=video.id,
                platform="facebook",
                status="published",
                published_at=datetime.now(UTC) - timedelta(days=days),
                created_by_id=owner.id,
            )
        )
    db.commit()

    seen = boss.get(URL).json()["departments"][0]
    assert seen["seats"] == 5
    assert seen["director"]["name"] == "Giám Đốc"
    assert seen["director"]["pages"] == 1
    assert [c["label"] for c in seen["director"]["connections"]] == ["Nàng thơ of Looper"]
    assert [p["name"] for p in seen["director_pages"]] == ["Page của giám đốc"]
    assert seen["totals"] == {"members": 2, "connected": 1, "pages_given": 1, "pages_all": 2, "published_7d": 2}


def test_the_director_sets_the_seats_within_bounds(boss, db):
    department = make_department(boss)
    new_muse(boss, department["id"], 1)
    new_muse(boss, department["id"], 2)
    url = f"{URL}/{department['id']}/seats"
    assert boss.put(url, json={"seats": 8}).json()["seats"] == 8
    assert boss.put(url, json={"seats": 1}).status_code == 422  # two people sit already
    assert boss.put(url, json={"seats": 21}).status_code == 422


def test_a_full_department_takes_no_more_members(boss, db):
    department = make_department(boss)
    new_muse(boss, department["id"], 1)
    assert boss.put(f"{URL}/{department['id']}/seats", json={"seats": 1}).status_code == 200
    added = boss.post(
        f"{URL}/{department['id']}/members", json={"email": "muse9@doi.vn", "name": "Muse 9", "password": PASSWORD}
    )
    assert added.status_code == 409
    assert added.json()["code"] == "seats_full"


def test_a_member_sees_who_the_director_is_and_nothing_more(boss, db):
    department = make_department(boss)
    new_muse(boss, department["id"], 1)
    db.query(User).filter_by(email="muse1@doi.vn").one().must_change_password = False
    db.commit()
    muse = client_for(boss.app)
    login(muse, "muse1@doi.vn")
    seen = muse.get(URL).json()["departments"][0]
    assert seen["director"]["name"] == "Giám Đốc"
    assert set(seen["director"]) == {"id", "name", "email", "initial", "avatar_url", "assistant_avatar_url"}
    assert "totals" not in seen and "director_pages" not in seen
    assert muse.put(f"{URL}/{department['id']}/seats", json={"seats": 9}).status_code == 403


# --- The Page map and Muse's share (step 4) ---


def test_the_page_map_reads_each_page_of_the_department(boss, db, storage):
    from datetime import timedelta

    from reels_api import departments
    from reels_api.models import PageQueueItem, Publication

    department = make_department(boss)
    member = new_muse(boss, department["id"])
    user = db.get(User, member)
    row = page(db, "601", "Page A", owner=user)
    row.post_times = ["07:00", "11:30", "17:00", "20:00"]
    row.check_error = "Token hết hạn"
    page(db, "602", "Của người ngoài phòng", owner=make_user(db, email="ngoai@doi.vn", name="Ngoài"))
    videos = [make_video(db, storage, user) for _ in range(3)]
    start, _ = departments.today_bounds()
    db.add_all(
        [
            Publication(
                video_id=videos[0].id,
                platform="facebook",
                fanpage_id=row.id,
                status="published",
                published_at=start + timedelta(hours=1),
                created_by_id=user.id,
            ),
            Publication(
                video_id=videos[1].id,
                platform="facebook",
                fanpage_id=row.id,
                status="scheduled",
                scheduled_at=start + timedelta(hours=2),
                created_by_id=user.id,
            ),
            PageQueueItem(fanpage_id=row.id, video_id=videos[2].id, position=1, added_by_id=user.id),
        ]
    )
    db.commit()
    rows = boss.get(f"{DEPARTMENTS_URL}/{department['id']}/pages").json()
    assert [r["name"] for r in rows] == ["Page A"]
    found = rows[0]
    assert found["owner"]["name"] == "Muse 1"
    assert (found["token"], found["token_error"]) == ("error", "Token hết hạn")
    assert (found["slots"], found["queue"]) == (4, 1)
    assert (found["posted_today"], found["scheduled_today"], found["use_percent"]) == (1, 1, 50)


def test_a_member_reads_only_their_pages_on_the_map(boss, db):
    department = make_department(boss)
    first = new_muse(boss, department["id"], 1)
    second = new_muse(boss, department["id"], 2)
    page(db, "701", "Của 1", owner=db.get(User, first))
    page(db, "702", "Của 2", owner=db.get(User, second))
    for email in ("muse1@doi.vn", "muse2@doi.vn"):
        db.query(User).filter_by(email=email).one().must_change_password = False
    db.commit()
    muse = client_for(boss.app)
    login(muse, "muse1@doi.vn")
    assert [r["name"] for r in muse.get(f"{DEPARTMENTS_URL}/{department['id']}/pages").json()] == ["Của 1"]
    assert len(boss.get(f"{DEPARTMENTS_URL}/{department['id']}/pages").json()) == 2


def test_a_stranger_cannot_read_the_map(boss, db, client):
    department = make_department(boss)
    make_user(db, email="la@doi.vn", name="Lạ")
    other = client_for(boss.app)
    login(other, "la@doi.vn")
    assert other.get(f"{DEPARTMENTS_URL}/{department['id']}/pages").status_code == 404


def test_the_card_says_how_many_of_the_members_videos_muse_made(boss, db, storage):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    user = db.get(User, member)
    for app in ("Muse", "Muse", "Claude", ""):
        make_video(db, storage, user).assistant_app = app
    db.commit()
    card = boss.get(URL).json()["departments"][0]["members"][0]
    assert card["muse_use"] == {"videos": 4, "muse": 2, "percent": 50}
    empty = new_muse(boss, department["id"], 2)
    assert empty
    assert boss.get(URL).json()["departments"][0]["members"][1]["muse_use"] == {"videos": 0, "muse": 0, "percent": None}


# --- Name and picture of a member or of the director (migration 0158, docs/decisions/2026-12-02-member-avatar.md) ---


def picture(size=(300, 200), kind="PNG", name="a.png"):
    from conftest import photo_bytes

    return {"file": (name, photo_bytes(size=size, kind=kind), f"image/{kind.lower()}")}


def card(boss, member_id):
    return next(m for m in boss.get(URL).json()["departments"][0]["members"] if m["id"] == member_id)


def test_the_director_puts_a_picture_on_a_member_and_it_is_a_small_square(boss, db, storage):
    from io import BytesIO

    from PIL import Image

    department = make_department(boss)
    member = new_muse(boss, department["id"])
    assert card(boss, member)["avatar_url"] is None
    done = boss.post(f"{URL}/{department['id']}/members/{member}/avatar", files=picture())
    assert done.status_code == 200, done.json()
    url = next(m for m in done.json()["members"] if m["id"] == member)["avatar_url"]
    assert url.startswith(f"/api/avatars/{member}?v=")
    served = boss.get(url)
    assert served.status_code == 200 and served.headers["content-type"] == "image/jpeg"
    with Image.open(BytesIO(served.content)) as small:
        assert small.size == (256, 256)
    old_key = db.get(User, member).avatar_key
    boss.post(f"{URL}/{department['id']}/members/{member}/avatar", files=picture(kind="JPEG", name="b.jpg"))
    db.expire_all()
    assert db.get(User, member).avatar_key != old_key and not storage.exists(old_key)  # the old copy goes
    cleared = boss.delete(f"{URL}/{department['id']}/members/{member}/avatar")
    assert next(m for m in cleared.json()["members"] if m["id"] == member)["avatar_url"] is None
    assert boss.get(f"/api/avatars/{member}").status_code == 404


def test_the_director_changes_their_own_name_and_picture_too(boss, db, director):
    department = make_department(boss)
    renamed = boss.patch(f"{URL}/{department['id']}/members/{director.id}", json={"name": "  Anh Tuấn  "})
    assert renamed.status_code == 200 and renamed.json()["director"]["name"] == "Anh Tuấn"
    done = boss.post(f"{URL}/{department['id']}/members/{director.id}/avatar", files=picture())
    assert done.json()["director"]["avatar_url"].startswith(f"/api/avatars/{director.id}?v=")
    assert boss.get("/api/me").json()["avatar_url"] == done.json()["director"]["avatar_url"]


def test_the_director_renames_a_member_and_a_blank_name_is_refused(boss, db):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    url = f"{URL}/{department['id']}/members/{member}"
    assert boss.patch(url, json={"name": "Lan"}).status_code == 200
    assert card(boss, member)["name"] == "Lan" and card(boss, member)["initial"] == "L"
    assert boss.patch(url, json={"name": "   "}).status_code == 422
    assert card(boss, member)["name"] == "Lan"


def test_a_picture_must_be_an_image_and_only_the_director_changes_profiles(boss, db):
    department = make_department(boss)
    member = new_muse(boss, department["id"])
    url = f"{URL}/{department['id']}/members/{member}"
    bad = boss.post(f"{url}/avatar", files={"file": ("a.txt", b"not a picture", "text/plain")})
    assert bad.status_code == 400 and bad.json()["code"] == "avatar_invalid"
    other = new_muse(boss, department["id"], 2)
    db.get(User, member).must_change_password = False
    db.commit()
    muse = client_for(boss.app)
    login(muse, "muse1@doi.vn")
    assert muse.post(f"{URL}/{department['id']}/members/{other}/avatar", files=picture()).status_code == 403
    assert muse.patch(f"{URL}/{department['id']}/members/{other}", json={"name": "X"}).status_code == 403
    stranger = make_user(db, email="ngoai2@doi.vn", name="Người Ngoài")
    assert boss.post(f"{URL}/{department['id']}/members/{stranger.id}/avatar", files=picture()).status_code == 404
    assert boss.patch(f"{URL}/{department['id']}/members/{stranger.id}", json={"name": "X"}).status_code == 404


def test_the_directors_muse_assistant_has_its_own_picture(boss, db, director, storage):
    department = make_department(boss)
    url = f"{URL}/{department['id']}/members/{director.id}/assistant-avatar"
    assert boss.get(URL).json()["departments"][0]["director"]["assistant_avatar_url"] is None
    done = boss.post(url, files=picture())
    assert done.status_code == 200, done.json()
    seen = done.json()["director"]
    assert seen["assistant_avatar_url"].startswith(f"/api/avatars/{director.id}/assistant?v=")
    assert seen["avatar_url"] is None  # the person's own picture is a different one
    served = boss.get(seen["assistant_avatar_url"])
    assert served.status_code == 200 and served.headers["content-type"] == "image/jpeg"
    assert boss.get(f"/api/avatars/{director.id}").status_code == 404
    old_key = db.get(User, director.id).assistant_avatar_key
    boss.post(url, files=picture(kind="JPEG", name="b.jpg"))
    db.expire_all()
    assert db.get(User, director.id).assistant_avatar_key != old_key and not storage.exists(old_key)
    cleared = boss.delete(url)
    assert cleared.json()["director"]["assistant_avatar_url"] is None
    assert boss.post(url, files={"file": ("a.txt", b"no", "text/plain")}).status_code == 400


def test_a_picture_comes_from_a_link_too_and_a_bad_link_is_refused(boss, db, director, monkeypatch):
    from conftest import photo_bytes

    from reels_api import remote_media

    department = make_department(boss)
    member = new_muse(boss, department["id"])
    link = "https://example.com/anh.png"
    monkeypatch.setattr(
        remote_media, "download", lambda url, folder: remote_media.Media(photo=(photo_bytes(size=(400, 300)), "jpg"))
    )
    done = boss.post(f"{URL}/{department['id']}/members/{member}/avatar/link", json={"url": link})
    assert done.status_code == 200, done.json()
    assert next(m for m in done.json()["members"] if m["id"] == member)["avatar_url"]
    assistant = boss.post(f"{URL}/{department['id']}/members/{director.id}/assistant-avatar/link", json={"url": link})
    assert assistant.json()["director"]["assistant_avatar_url"]
    monkeypatch.setattr(remote_media, "download", lambda url, folder: remote_media.Media(clip=folder / "x.mp4"))
    video = boss.post(f"{URL}/{department['id']}/members/{member}/avatar/link", json={"url": link})
    assert video.status_code == 400 and video.json()["code"] == "avatar_link_not_photo"

    def refuse(url, folder):
        raise remote_media.RemoteMediaError("Link này không mở được", "unreachable")

    monkeypatch.setattr(remote_media, "download", refuse)
    refused = boss.post(f"{URL}/{department['id']}/members/{member}/avatar/link", json={"url": "http://10.0.0.1/a.png"})
    assert refused.status_code == 400 and refused.json()["code"] == "avatar_link_failed"
    stranger = make_user(db, email="ngoai3@doi.vn", name="Người Ngoài")
    assert (
        boss.post(f"{URL}/{department['id']}/members/{stranger.id}/avatar/link", json={"url": link}).status_code == 404
    )
