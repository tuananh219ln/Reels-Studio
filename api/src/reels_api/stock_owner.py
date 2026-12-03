"""Whose stock and accounts a Page carries (docs/decisions/2026-12-02-director-owns-muse-pages.md).

A member of a department is a "muse": the director is the real person who earns the commission. So a Page owned by a
muse takes its products and affiliate accounts from the department's director, and the director may act on it as its
owner. A Page of anyone else is unchanged: its owner's stock."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import object_session

from .models import Department, Fanpage, User


def of_user(user: User | None) -> int | None:
    """The member whose stock `user`'s work belongs to: the director of their department, else themself."""
    if user is None:
        return None
    department = user.department
    if department is not None and department.created_by_id is not None:
        return department.created_by_id
    return user.id


def of_page(page: Fanpage) -> int | None:
    """Whose stock and accounts the Page carries; None for a Page nobody owns."""
    if page.owner_id is None:
        return None
    # Read by id, not through `page.owner`: that relationship is not refreshed when the id changes in this session.
    return of_user(object_session(page).get(User, page.owner_id))


def may_act(page: Fanpage, user_id: int) -> bool:
    """Whether `user_id` acts as the Page's owner: its owner, or the director who stands behind that muse."""
    return page.owner_id is not None and user_id in (page.owner_id, of_page(page))


def sql(user_id_column):
    """`of_user` for a column of user ids, inside a query."""
    director = (
        select(Department.created_by_id)
        .select_from(User)
        .join(Department, Department.id == User.department_id)
        .where(User.id == user_id_column)
        .scalar_subquery()
    )
    return func.coalesce(director, user_id_column)


def acts_on(user_id: int, owner_column=Fanpage.owner_id):
    """In a query: the Pages `user_id` acts on as owner (`may_act`), their own and a muse's under their direction.

    `owner_column` is `Fanpage.owner_id`, or the same column of an aliased Fanpage."""
    return or_(owner_column == user_id, sql(owner_column) == user_id)
