"""The estimate shown in two parts, Shopee's and the shop's Xtra, and when a product's figures were last written."""

from datetime import UTC, datetime, timedelta

import pytest
from test_affiliate import URL, add, an, body, me  # noqa: F401 fixtures

from reels_api.models import AffiliateProduct


@pytest.mark.parametrize(
    ("fields", "parts"),
    [
        ({"price": 120_000, "commission_rate": 15, "xtra_rate": 10}, (6_000, 12_000)),
        # Shopee's part stops at its cap; the Xtra goes on.
        ({"price": 2_500_000, "commission_rate": 12.5, "xtra_rate": 8.82}, (40_000, 220_500)),
        ({"price": 100_000, "commission_rate": 10}, (10_000, 0)),
        ({"price": 144_999, "commission_rate": 10, "xtra_rate": 5}, (7_250, 7_250)),
        ({"platform": "tiktok_shop", "price": 150_000, "commission_rate": 35}, (52_500, 0)),
    ],
)
def test_the_two_parts_of_the_estimate_add_up_to_it(an, db, fields, parts):  # noqa: F811
    product = add(an, db, **fields)
    assert (product["commission_base"], product["commission_xtra"]) == parts
    assert sum(parts) == product["expected_commission"]


def test_only_a_new_price_or_rate_moves_the_day_the_figures_were_written(an, db):  # noqa: F811
    product = add(an, db)
    assert product["commission_updated_at"]
    old = datetime.now(UTC) - timedelta(days=30)
    db.get(AffiliateProduct, product["id"]).commission_updated_at = old
    db.commit()

    def saved(**fields) -> datetime:
        answer = an.put(f"{URL}/{product['id']}", json=body(db, **fields))
        assert answer.status_code == 200, answer.text
        return datetime.fromisoformat(answer.json()["commission_updated_at"])

    fields = {"name": "Tên mới"}
    assert saved(**fields) == old
    # One figure at a time: the others keep what the step before saved.
    for change in ({"price": 99_000}, {"commission_rate": 12}, {"xtra_rate": 2}):
        db.expire_all()
        db.get(AffiliateProduct, product["id"]).commission_updated_at = old
        db.commit()
        fields |= change
        assert saved(**fields) > old, change
