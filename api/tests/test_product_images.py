"""A product's picture kept on the app's own storage (product_images.py): fetched by the worker from the link the
product names, or uploaded by a member."""

import io
from contextlib import nullcontext
from datetime import timedelta

import pytest
from PIL import Image
from test_affiliate import URL, add, an, me  # noqa: F401 fixtures

from reels_api import product_images, remote_media
from reels_api.models import AffiliateProduct
from reels_api.sessions import now

LINK = "https://cdn.vn/anh.jpg"


def photo(width: int = 600, height: int = 300, colour: str = "red") -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (width, height), colour).save(out, "JPEG")
    return out.getvalue()


@pytest.fixture
def downloads(monkeypatch):
    """What each link answers: bytes of a photo, or the refusal; `asked` lists the downloads made."""
    answers: dict[str, bytes | str] = {LINK: photo()}
    asked: list[str] = []

    def download(url, folder):
        asked.append(url)
        answer = answers.get(url, "Không tải được từ link này")
        if isinstance(answer, str):
            raise remote_media.RemoteMediaError(answer)
        return remote_media.Media(photo=(answer, "jpg"))

    monkeypatch.setattr(product_images.remote_media, "download", download)
    return answers, asked


def round_of_the_worker(db) -> None:
    db.commit()
    product_images.run_due(lambda: nullcontext(db))  # the test's session, rolled back after it
    db.expire_all()


def linked(an, db, url: str = LINK) -> int:  # noqa: F811
    product = add(an, db)["id"]
    assert an.put(f"{URL}/{product}/image", json={"url": url}).status_code == 200
    return product


def listed(an, product: int) -> dict:  # noqa: F811
    return an.get(f"{URL}/{product}").json()


def test_the_worker_keeps_a_copy_in_three_sizes_and_the_row_shows_it(an, db, storage, downloads):  # noqa: F811
    product = linked(an, db)
    before = listed(an, product)
    assert (before["image_thumb"], before["image_pending"]) == (LINK, True)
    round_of_the_worker(db)
    row = listed(an, product)
    assert row["image_pending"] is False and row["image_error"] is None
    assert row["image_url"] == LINK  # still where it came from
    for field, size in (("image_thumb", (96, 96)), ("image_large", (600, 300))):
        assert row[field].startswith(f"/api/affiliate-products/{product}/image/")
        answer = an.get(row[field])
        assert answer.status_code == 200 and answer.headers["content-type"] == "image/webp"
        assert Image.open(io.BytesIO(answer.content)).size == size
    # Fetched once: the link that expires later is not asked again.
    round_of_the_worker(db)
    assert downloads[1] == [LINK]


def test_a_link_that_fails_is_tried_three_times_then_left(an, db, storage, downloads):  # noqa: F811
    product = linked(an, db, "https://cdn.vn/mat.jpg")
    for turn in range(5):
        round_of_the_worker(db)
        row = db.get(AffiliateProduct, product)
        assert row.image_tries == min(turn + 1, 3), turn
        row.image_tried_at = now() - timedelta(hours=1)
    row = listed(an, product)
    assert (row["image_pending"], row["image_error"]) == (False, "Không tải được từ link này")
    assert len(downloads[1]) == 3
    # The same link pasted again is tried afresh.
    an.put(f"{URL}/{product}/image", json={"url": "https://cdn.vn/mat.jpg"})
    downloads[0]["https://cdn.vn/mat.jpg"] = photo()
    round_of_the_worker(db)
    assert listed(an, product)["image_error"] is None


def test_a_failed_try_waits_before_the_next(an, db, storage, downloads):  # noqa: F811
    linked(an, db, "https://cdn.vn/mat.jpg")
    round_of_the_worker(db)
    round_of_the_worker(db)
    assert len(downloads[1]) == 1


def test_an_uploaded_picture_stays_until_the_link_changes_and_goes_with_the_product(an, db, storage, downloads):  # noqa: F811
    product = add(an, db)["id"]
    answer = an.post(f"{URL}/{product}/image", files={"file": ("a.jpg", photo(colour="blue"), "image/jpeg")})
    assert answer.status_code == 200, answer.text
    first = db.get(AffiliateProduct, product).image_key
    assert storage.exists(product_images.key_of(first, "96"))
    round_of_the_worker(db)
    assert downloads[1] == []
    # A new link replaces it, and the old files go.
    an.put(f"{URL}/{product}/image", json={"url": LINK})
    round_of_the_worker(db)
    second = db.get(AffiliateProduct, product).image_key
    assert second != first and not storage.exists(product_images.key_of(first, "96"))
    assert an.delete(f"{URL}/{product}").status_code == 200
    assert not storage.exists(product_images.key_of(second, "96"))


def test_removing_the_picture_and_refusing_what_is_not_one(an, db, storage, downloads):  # noqa: F811
    product = add(an, db)["id"]
    assert an.post(f"{URL}/{product}/image", files={"file": ("a.jpg", b"no", "image/jpeg")}).status_code == 400
    assert an.put(f"{URL}/{product}/image", json={"url": "ftp://x"}).status_code == 422
    an.post(f"{URL}/{product}/image", files={"file": ("a.jpg", photo(), "image/jpeg")})
    removed = an.put(f"{URL}/{product}/image", json={"url": None}).json()
    assert (removed["image_thumb"], removed["image_url"]) == (None, None)
    assert an.get(f"{URL}/{product}/image/96").status_code == 404
    assert an.get(f"{URL}/{product}/image/999").status_code == 404


def test_a_picture_does_not_touch_the_approval(an, db, storage, downloads):  # noqa: F811
    product = add(an, db)["id"]
    an.post(f"{URL}/{product}/approve")
    an.put(f"{URL}/{product}/image", json={"url": LINK})
    round_of_the_worker(db)
    assert listed(an, product)["status"] == "approved"
