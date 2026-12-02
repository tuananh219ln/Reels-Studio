"""Only the member who made a thing deletes it (part 4 of docs/specs/per-user-settings-ownership): another member is
refused with 403, whoever they are; seeing and using it stay shared. A thing whose maker is unknown is deleted by
nobody."""

from . import stock_owner
from .errors import ApiError
from .models import Fanpage, KnowledgeTopic, Publication, User


def ensure_owner(owner_id: int | None, user_id: int, what: str, can: str = "xoá được") -> None:
    """Refuses the deletion (or what `can` says) unless `user_id` made the thing; `what` names it ("video này")."""
    if owner_id is None or owner_id != user_id:
        raise ApiError(403, "not_owner", f"Chỉ người tạo {what} mới {can}")


def ensure_none_of_others(counts: dict[str, int], what: str) -> None:
    """Refuses deleting a thing that holds things teammates made (`counts`: "video" → how many), naming them."""
    held = [f"{count} {name}" for name, count in counts.items() if count]
    if held:
        raise ApiError(
            409,
            "holds_others_work",
            f"{what} còn " + ", ".join(held) + " của thành viên khác nên không xoá được, để khỏi xoá lây đồ của họ",
        )


def can_add_products(topic: KnowledgeTopic, user_id: int) -> bool:
    """Only the member who made a topic group adds products to it (decision 2026-11-25). A group whose maker is unknown
    (the one the first migration made) is open: there is nobody to protect."""
    return topic.created_by_id is None or topic.created_by_id == user_id


def ensure_can_add_products(topic: KnowledgeTopic, user_id: int) -> None:
    if not can_add_products(topic, user_id):
        raise ApiError(
            403, "group_owner_only", f"Chỉ người tạo nhóm “{topic.name}” mới thêm được sản phẩm vào nhóm này"
        )


def ensure_group_editor(db, topic: KnowledgeTopic, user_id: int) -> None:
    """Editing a topic group and its plan: anyone while "Cho cả đội sửa" is on, else only the group's maker
    (2026-11-09). Using the group (videos, its ideas, reading its prompts and plan) is never refused here."""
    if topic.team_edit or topic.created_by_id == user_id:
        return
    maker = db.get(User, topic.created_by_id) if topic.created_by_id else None
    raise ApiError(
        403,
        "group_locked",
        f"Nhóm “{topic.name}” chỉ người tạo nhóm ({maker.name if maker else 'chưa có'}) được sửa: đã tắt “Cho cả đội sửa”",
    )


def ensure_page_owner(page: Fanpage, user_id: int) -> None:
    """Only a Page's owner posts to it, as a post's commission is its Page's owner's (2026-11-09, option A). A Page
    with no owner is claimed first ("Nhận Page" on Quản lý kênh)."""
    if page.owner_id is None:
        raise ApiError(
            403, "not_page_owner", f"Page “{page.name}” chưa có chủ: hãy bấm “Nhận Page” ở Quản lý kênh rồi đăng"
        )
    if not stock_owner.may_act(page, user_id):
        owner = page.owner.name if page.owner else "chủ Page"
        raise ApiError(403, "not_page_owner", f"Chỉ chủ Page “{page.name}” ({owner}) mới đăng được lên Page này")


def ensure_can_take_down(db, post: Publication, user_id: int) -> None:
    """A post is taken down by whoever posted it, or by the owner of the Page it is on."""
    page = db.get(Fanpage, post.fanpage_id) if post.fanpage_id else None
    if page is not None and stock_owner.may_act(page, user_id):
        return
    ensure_owner(post.created_by_id, user_id, "bài đăng này")
