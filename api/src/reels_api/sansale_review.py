"""A "Săn Sale Review đơn" episode filled in from a product of the team's Shopee stock (docs/decisions/2026-12-06-sansale-review-create.md):
its name (or the display name the member words), its deal price, the reference price typed in the dialog, its picture
(`photo`) and a look. The hook, the specs and the captions are first drafts made from the name and the two prices; the
pros, the cons and the "hợp với" labels are left empty for the member to write on the video's page (the page lists them
as "còn ô trống" and the render refuses until they are filled); the score is empty too ("Chưa có điểm"). The look
differs from the member's latest review (`sansale.pick_review_look`), aurora when there is none."""

from dataclasses import dataclass

from sqlalchemy.orm import Session as DbSession

from . import affiliate, sansale, sansale_shop
from .buildpc import spoken_price
from .errors import ApiError
from .models import AffiliateProduct
from .sansale_buildpc import ALL_FX, _brand, _cut, _dong, _short, needs_display_name

DEFAULT_CTA = ["LINK DEAL", "Ở BÌNH LUẬN"]
MAX_NAME = 120
MAX_PRICE = 100_000_000


@dataclass(frozen=True)
class ReviewSource:
    """What a review needs of its product: from the stock (a picture, a shop) or typed in (a name, a price, a link)."""

    name: str
    price: int
    photo: int | None = None
    shop: str = ""
    link: str = ""


def source_of_stock(product: AffiliateProduct) -> ReviewSource:
    return ReviewSource(product.name, product.price, product.id if product.image_key else None, product.shop_name or "")


def source_of_manual(manual: dict) -> ReviewSource:
    """A product typed in on the dialog (docs/decisions/2026-12-09-review-typed-product.md): no stock entry, no picture
    (the page takes the member's own), the member's affiliate link for the pinned comment."""
    name = " ".join(str(manual.get("name") or "").split())
    if not name:
        raise sansale.invalid("Hãy nhập tên sản phẩm")
    if len(name) > MAX_NAME:
        raise sansale.invalid(f"Tên sản phẩm dài quá {MAX_NAME} ký tự")
    price = manual.get("price")
    if isinstance(price, bool) or not isinstance(price, int) or not 1000 <= price <= MAX_PRICE:
        raise sansale.invalid("Giá deal phải là số đồng từ 1.000 đến 100.000.000")
    return ReviewSource(name, price, link=sansale.clean_link(manual.get("url")))


def product_for_review(db: DbSession, product_id: int | None) -> AffiliateProduct:
    """The stock product a review is about: one a video may use (approved, still meeting the rules), on Shopee."""
    if product_id is None:
        raise ApiError(409, "review_without_product", "Hãy chọn sản phẩm trong kho")
    product = db.get(AffiliateProduct, product_id)
    if product is None:
        raise ApiError(404, "product_not_found", "Không tìm thấy sản phẩm (có thể đã bị xóa)")
    if product.platform != "shopee" or not affiliate.usable(product):
        raise ApiError(409, "product_not_approved", "Chỉ chọn được sản phẩm Shopee đã duyệt và còn đạt tiêu chí")
    return product


def episode_for_product(product: AffiliateProduct, *args, **kwargs) -> dict:
    return episode_for_source(source_of_stock(product), *args, **kwargs)


def episode_for_source(
    product: ReviewSource,
    reference_price: int | None,
    look_number: int | None = None,
    display_name: str | None = None,
    previous: dict | None = None,
) -> dict:
    """The episode data (a draft: `sansale.check_episode(..., draft=True)` keeps its empty review texts)."""
    if reference_price is None:
        raise ApiError(409, "review_without_reference", "Hãy nhập giá tham khảo sàn khác")
    deal = product.price
    if reference_price <= deal:
        raise sansale.invalid("Giá deal phải thấp hơn giá tham khảo")
    shown = " ".join((display_name or "").split())
    if needs_display_name(product.name) and not shown:
        raise sansale.invalid(
            "Tên sản phẩm có dấu | hoặc dài quá 40 ký tự, hãy nhập “Tên hiển thị trong video” "
            "(ghi rõ phiên bản ứng với giá deal)"
        )
    shown = shown or product.name
    short = _short(shown)
    saved = reference_price - deal
    theme, variants, transition = sansale.look(look_number or sansale.pick_review_look(previous))
    shop = sansale.clean_shop(product.shop)
    # The shop is kept for the page, but named in the words only once "Nói tên shop" is ticked (a booking with it).
    outro_caption, _ = sansale_shop.closing("sansale-review", "", short, deal)
    return {
        "theme": theme,
        "variants": {**variants, "outro": "cta"},
        "fx": {"transition": transition, **ALL_FX},
        "art": "none",
        "photo": product.photo,
        "hook": [_cut(short.upper(), 14), "GIẢM", f"{saved // 1000}K" if saved >= 1000 else "RẺ HƠN"],
        "brand": _brand(shown),
        "shortName": short,
        "specs": [_cut(short.upper(), 26), f"DEAL {_dong(deal)}", f"SÀN KHÁC {_dong(reference_price)}"],
        "oldPrice": reference_price,
        "dealPrice": deal,
        "stamp": "GIÁ SỐC",
        "review": {"pros": [""], "cons": [""], "fit": ["", ""], "score": None},
        "cta": list(DEFAULT_CTA),
        "captions": [
            f"{short} mà giảm tận {saved // 1000} nghìn?" if saved >= 1000 else f"{short} giá tốt đây!",
            _cut(shown, 120),
            f"Sàn khác {spoken_price(reference_price)}, deal này chỉ {spoken_price(deal)}",
            outro_caption,
        ],
        **({"shop": shop} if shop else {}),
        **({"buy_link": product.link} if product.link else {}),
    }
