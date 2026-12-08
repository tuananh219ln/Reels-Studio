"""Affiliate rules shared by the routes and the worker: which products may be approved on each platform, and the
comment a reel gets under it (the script's pinned comment, then one link per usable Shopee product attached to the
video, made with the Page's own Shopee account when it has one)."""

import logging
import re
import unicodedata
from datetime import UTC, datetime

from sqlalchemy import ColumnElement, case, delete, func, select
from sqlalchemy.orm import Session as DbSession

from . import crypto, pinned, shopee, stock_owner
from .models import (
    AffiliateAccount,
    AffiliateLink,
    AffiliateProduct,
    Article,
    ArticleAffiliateProduct,
    Fanpage,
    Publication,
    Video,
    VideoAffiliateProduct,
)
from .script_rules import banned_hits
from .sessions import now

log = logging.getLogger("reels_api.affiliate")

PLATFORMS = {"shopee": "Shopee", "tiktok_shop": "TikTok Shop"}
# The products a video takes: a Facebook reel carries Shopee links, a TikTok video TikTok Shop's cart.
PRODUCT_PLATFORM = {"facebook": "shopee", "tiktok": "tiktok_shop"}
SHOP_TYPES = {
    "shopee": {
        "mall": "Shopee Mall",
        "preferred_plus": "Shop Yêu Thích+",
        "preferred": "Shop Yêu Thích",
        "other": "Shop thường",
        "unknown": "Chưa rõ loại shop",  # nobody said: an import file, a pasted link, a sheet with no "(Mall)"
    },
    # Proposed in issue #47 and waiting for the owner: TikTok Shop's own Mall, or a shop scoring at least 4.0.
    "tiktok_shop": {"mall": "TikTok Shop Mall", "trusted": "Điểm shop từ 4.0", "other": "Shop thường"},
}
# A high commission does not make up for a poor shop: below these a product cannot be approved. Shopee has no such
# floor since 2026-11-05 (decisions.md): any shop type passes, its stars and sales still have to; Mall still ranks
# first among equal commissions.
TRUSTED_SHOP_TYPES = {"tiktok_shop": {"mall", "trusted"}}
TRUSTED_SHOPS_TEXT = {"tiktok_shop": "Shop phải là TikTok Shop Mall hoặc có điểm shop từ 4.0"}
MIN_RATING = 4.7
MIN_SOLD = 100
# Facebook's limit for a comment is 8000 characters; a comment is cut well before it.
MAX_COMMENT_LENGTH = 8000
# Shopee pays its own part of the commission up to this much an order (VND); the shop's Xtra part has no cap.
SHOPEE_COMMISSION_CAP = 40_000


# A sheet note holding one of these words, in capitals, keeps its product out of new content.
PAUSE_WORDS = re.compile(r"(?<!\w)(TREO|BỎ)(?!\w)")


def paused(product: AffiliateProduct) -> bool:
    return bool(PAUSE_WORDS.search(unicodedata.normalize("NFC", product.note or "")))


# "125.000", "120,000", "1.234.000": one separator, three digits after each, so it groups the thousands.
GROUPED = re.compile(r"^[1-9]\d{0,2}([.,])\d{3}(\1\d{3})*$")


def money(cell: str) -> float | None:
    """A price or a count, which has no decimals: "120,000" is a hundred and twenty thousand, where the same text as a
    rate would be a hundred and twenty."""
    value = cell.strip().lower().replace("₫", "").replace("đ", "").replace(" ", "")
    if GROUPED.match(value):
        return float(re.sub(r"[.,]", "", value))
    return amount(cell)


def amount(cell: str) -> float | None:
    """A number as Shopee Affiliate's file writes it: "45,0k", "1,2tr", "₫900", "2,5%", "125.000"."""
    value = cell.strip().lower().replace("₫", "").replace("đ", "").replace("%", "").replace(" ", "")
    factor = 1
    for suffix, times in (("tr", 1_000_000), ("m", 1_000_000), ("k", 1_000)):
        if value.endswith(suffix):
            value, factor = value[: -len(suffix)], times
            break
    if factor == 1 and "," not in value and "." in value and len(value.rsplit(".", 1)[1]) == 3:
        value = value.replace(".", "")  # 125.000: dots group the thousands
    try:
        return float(value.replace(",", ".")) * factor
    except ValueError:
        return None


def shop_review(product: AffiliateProduct) -> bool:
    """The shop's name says "Mall" and its type does not: a member should look; the app changes neither."""
    if product.platform != "shopee" or product.shop_type == "mall":
        return False
    return bool(re.search(r"\bmall\b", product.shop_name, re.IGNORECASE))


def _xtra_rate(product: AffiliateProduct) -> float:
    # Never more than the total: Shopee's daily check may lower the total after a member filled in the Xtra.
    return min(product.xtra_rate or 0, product.commission_rate)


def commission_capped(product: AffiliateProduct) -> bool:
    """Whether the estimate is held down by Shopee's cap."""
    if product.platform != "shopee":
        return False
    return product.price * (product.commission_rate - _xtra_rate(product)) / 100 > SHOPEE_COMMISSION_CAP


def expected_commission(product: AffiliateProduct) -> int:
    """The estimated money of one order (VND). For Shopee: its own part (the total less the Xtra) up to the cap, plus
    the whole Xtra part; an Xtra nobody filled in counts as none. TikTok Shop: price times the rate."""
    if product.platform != "shopee":
        return round(product.price * product.commission_rate / 100)
    xtra = _xtra_rate(product)
    own = product.price * (product.commission_rate - xtra) / 100
    return round(min(own, SHOPEE_COMMISSION_CAP) + product.price * xtra / 100)


def commission_parts(product: AffiliateProduct) -> tuple[int, int]:
    """The estimate in two parts adding up to it (VND): Shopee's own, and the shop's Xtra (none on TikTok Shop)."""
    total = expected_commission(product)
    if product.platform != "shopee":
        return total, 0
    if commission_capped(product):
        return SHOPEE_COMMISSION_CAP, total - SHOPEE_COMMISSION_CAP
    xtra = round(product.price * _xtra_rate(product) / 100)
    return total - xtra, xtra


def expected_commission_sql() -> ColumnElement:
    """`expected_commission` for ordering a query, rounded like the amount on the page, so two products showing the
    same money reach the tie-break. Keep the two in step."""
    product = AffiliateProduct
    xtra = func.least(func.coalesce(product.xtra_rate, 0), product.commission_rate)
    own = product.price * (product.commission_rate - xtra) / 100
    shopee_money = func.least(own, SHOPEE_COMMISSION_CAP) + product.price * xtra / 100
    other_money = product.price * product.commission_rate / 100
    return func.round(case((product.platform == "shopee", shopee_money), else_=other_money))


def problems(product: AffiliateProduct) -> list[str]:
    """Why a member may not approve this product."""
    found = []
    trusted = TRUSTED_SHOP_TYPES.get(product.platform)
    if trusted is not None and product.shop_type not in trusted:
        found.append(TRUSTED_SHOPS_TEXT[product.platform])
    # 0 means "not filled in" (an import or a pasted link has no figures): that does not block; a figure that is
    # filled in and under the bar still does.
    if 0 < product.rating < MIN_RATING:
        found.append(f"Đánh giá dưới {MIN_RATING} sao")
    if 0 < product.sold < MIN_SOLD:
        found.append(f"Lượt bán dưới {MIN_SOLD}")
    if product.platform == "tiktok_shop" and product.commission_rate <= 0:
        found.append("Hoa hồng phải lớn hơn 0")
    if product.commission_end_at is not None and product.commission_end_at <= datetime.now(UTC):
        found.append("Hoa hồng đã hết hạn")
    hits = banned_hits(product.name, product.topic.banned_words)
    if hits:
        found.append(f"Tên có từ cấm: {', '.join(hits)}")
    return found


def short_on_counts(product: AffiliateProduct) -> bool:
    """Its stars or sales are under the rule (0: nobody filled them in), so a member is asked to fill them in."""
    return product.rating < MIN_RATING or product.sold < MIN_SOLD


def usable(product: AffiliateProduct) -> bool:
    """A product whose link may go in a comment: approved and still meeting the rules."""
    return product.status == "approved" and not problems(product)


def products_of(db: DbSession, video_id: int) -> list[AffiliateProduct]:
    return list(
        db.scalars(
            select(AffiliateProduct)
            .join(VideoAffiliateProduct)
            .where(VideoAffiliateProduct.video_id == video_id)
            .order_by(AffiliateProduct.id)
        )
    )


def credentials(account: AffiliateAccount) -> shopee.Credentials | None:
    """The account's Open API keys, when it is a Shopee account in use that has them."""
    if account.platform != "shopee" or not account.active or not account.app_id or not account.secret_encrypted:
        return None
    return shopee.Credentials(account.app_id, crypto.decrypt(account.secret_encrypted))


def page_account(db: DbSession, page: Fanpage | None) -> AffiliateAccount | None:
    """The Page's Shopee account, only while it still belongs to the Page's owner and is in use."""
    if page is None or page.shopee_account_id is None:
        return None
    account = db.get(AffiliateAccount, page.shopee_account_id)
    if account is None or account.owner_id != stock_owner.of_page(page) or credentials(account) is None:
        return None
    return account


def sub_ids(video_id: int, fanpage_id: int) -> list[str]:
    """What a link carries so an order names its video and Page (read back by affiliate_rounds.read_orders)."""
    return [f"v{video_id}", f"p{fanpage_id}"]


def article_sub_ids(article_id: int, fanpage_id: int) -> list[str]:
    """An article's link: "bv" so an order is never taken for the video with the same number."""
    return [f"bv{article_id}", f"p{fanpage_id}"]


def commission_to(account: AffiliateAccount | None, product: AffiliateProduct) -> str:
    """Whose link `link_for` puts in a Page's comment, so whose the commission is: "page_account" (the Page's own
    account, its owner's), "saved_link" (the link saved on the product, the member who added it), or "no_link" (none:
    the product is left out of the comment)."""
    if account is not None:
        return "page_account" if product.page_url or product.url else "no_link"
    return "saved_link" if product.url else "no_link"


def link_for(
    db: DbSession, product: AffiliateProduct, post: Publication, account: AffiliateAccount | None
) -> str | None:
    """The product's link under this post (a video's or an article's): the Page's account makes its own (once, then
    kept); without one, the link a member pasted. Raises ShopeeError when Shopee cannot make it."""
    kind = commission_to(account, product)
    if kind == "no_link":
        return None
    if kind == "saved_link":
        return product.url
    origin = product.page_url or product.url
    target = {"article_id": post.article_id} if post.article_id else {"video_id": post.video_id}
    key = {"product_id": product.id, "account_id": account.id, **target, "fanpage_id": post.fanpage_id}
    kept = db.scalar(select(AffiliateLink).filter_by(**key))
    if kept is not None:
        return kept.url
    marks = (
        article_sub_ids(post.article_id, post.fanpage_id)
        if post.article_id
        else sub_ids(post.video_id, post.fanpage_id)
    )
    url = shopee.short_link(credentials(account), origin, marks)
    db.add(AffiliateLink(**key, url=url))
    db.flush()
    log.info("Made a Shopee link for product %s on Page %s", product.id, post.fanpage_id)
    return url


def article_products(db: DbSession, article_id: int) -> list[AffiliateProduct]:
    return list(
        db.scalars(
            select(AffiliateProduct)
            .join(ArticleAffiliateProduct)
            .where(ArticleAffiliateProduct.article_id == article_id)
            .order_by(AffiliateProduct.id)
        )
    )


def of_owner(product: AffiliateProduct, page: Fanpage) -> bool:
    """Whether a Shopee product is in the stock of the Page's owner: theirs to add, so its link earns them. A Page
    nobody owns has no stock (decision 2026-11-30). A muse's Page and a muse's product both count as the director's
    (stock_owner.py)."""
    return page.owner_id is not None and stock_owner.of_user(product.created_by) == stock_owner.of_page(page)


def may_carry(product: AffiliateProduct, page: Fanpage | None, written: str, own_names: set[str]) -> bool:
    """Whether the comment under a post on the Page may hold the product's link: a product of the Page owner's, or one
    already in what the Page wrote there (`written`, by its link, or by its line when the link has changed since), so
    a comment that is up never loses a link to this rule. A line under a name the owner's product also has
    (`own_names`: the same item added by both) is the owner's line."""
    if page is None or of_owner(product, page):
        return True
    if product.url and product.url in written:
        return True
    return product.name not in own_names and f"\n{product.name}: " in f"\n{written}"


def sansale_link(db: DbSession, post: Publication) -> str:
    """The link typed for a Săn Sale video's own product (`episode.buy_link`), the comment's "Săn tại đây: <link>" line;
    "" for any other video."""
    video = db.get(Video, post.video_id) if post.video_id else None
    episode = ((video.sansale or {}).get("episode") or {}) if video is not None else {}
    return episode.get("buy_link") or ""


def comment_text(db: DbSession, post: Publication) -> str:
    """The comment under the post: the video's pinned comment as it renders now (pinned.py), then "name: link" per
    usable attached Shopee product of the Page owner's (`may_carry`) that has a link for the post's Page. Raises
    ShopeeError when a link cannot be made."""
    page = db.get(Fanpage, post.fanpage_id) if post.fanpage_id else None
    account = page_account(db, page)
    if post.article_id is not None:
        article = db.get(Article, post.article_id)
        products, opening = article_products(db, article.id), article.pinned_comment.strip()
    else:
        video = db.get(Video, post.video_id)
        products, opening = products_of(db, video.id), pinned.text_of(db, video)
    lines = []
    own_names = {one.name for one in products if page is not None and of_owner(one, page)}
    for product in products:
        if product.platform != "shopee" or not usable(product):
            continue
        if not may_carry(product, page, post.comment_text or "", own_names):
            log.info("Left product %s off post %s: not the Page owner's", product.id, post.id)
            continue
        link = link_for(db, product, post, account)
        if link:
            lines.append(f"{product.name}: {link}")
    if post.article_id is None and (typed := sansale_link(db, post)):
        lines.append(f"Săn tại đây: {typed}")
    return "\n".join(part for part in [opening, *lines] if part)[:MAX_COMMENT_LENGTH]


def ask_comment_refresh(db: DbSession, product_ids: list[int], forget_links: bool = False) -> int:
    """A product changed (its link, approval, rules or removal): ask the worker to edit the comment already written
    under every live post whose video or article carries it, so the link there is the current one. A video marked
    "Đã dán link tay" is left alone, and a post with no comment yet writes the new text when its turn comes. With
    `forget_links`, the Page-account short links made for the product are dropped so the edit makes them again from
    the product's new page. Returns how many posts were asked. Does not commit."""
    if not product_ids:
        return 0
    if forget_links:
        db.execute(delete(AffiliateLink).where(AffiliateLink.product_id.in_(product_ids)))
    at, asked = now(), 0
    video_ids = select(VideoAffiliateProduct.video_id).where(VideoAffiliateProduct.product_id.in_(product_ids))
    article_ids = select(ArticleAffiliateProduct.article_id).where(ArticleAffiliateProduct.product_id.in_(product_ids))
    manual = select(Video.id).where(Video.manual_comment.is_(True))
    posts = db.scalars(
        select(Publication).where(
            Publication.platform == "facebook",
            Publication.comment_id.is_not(None),
            (Publication.video_id.in_(video_ids) & Publication.video_id.not_in(manual))
            | Publication.article_id.in_(article_ids),
        )
    )
    for post in posts:
        live = post.status == "published" or (
            post.status == "scheduled" and post.scheduled_at is not None and post.scheduled_at <= at
        )
        if live:
            post.comment_requested_at = at
            asked += 1
    # The "Bộ bình luận" comments carrying it are edited the same way (aff_sets imports this module, hence here).
    from . import aff_sets

    return asked + aff_sets.ask_set_refresh(db, aff_sets.sets_of_products(db, product_ids))
