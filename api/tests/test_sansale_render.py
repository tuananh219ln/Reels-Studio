"""The `sansale_render` job (sansale_render.py): the episode through Remotion and postfx.sh, the product's photo laid in
public/ for the render only, and the MP4 kept with the fingerprint of the data. Remotion itself is replaced by a function
that makes a short MP4 with FFmpeg (the real one needs Node and Chrome; api/Dockerfile.worker checks it at build time)."""

import subprocess
from io import BytesIO

import pytest
from conftest import first_topic, needs_ffmpeg
from PIL import Image
from test_sansale import BUILD, REVIEW_READY
from worker_helpers import add_user, committed, job_row  # noqa: F401  (committed is a fixture)

from reels_api import jobs, product_images, sansale, sansale_render
from reels_api.models import AffiliateProduct, Job, Video


@pytest.fixture
def remotion(tmp_path, monkeypatch):
    """A fake template folder (public/ in it) and a render that records what it was given."""
    root = tmp_path / "remotion"
    (root / "sansale" / "public").mkdir(parents=True)
    monkeypatch.setenv("REMOTION_DIR", str(root))
    seen: dict = {}

    def fake_render(props, out, photo=None):
        public = root / "sansale" / "public"
        seen["props"] = props
        seen["public"] = sorted(path.name for path in public.iterdir())
        if seen.get("fail"):
            raise sansale_render.SansaleRenderError("Remotion render lỗi", "boom")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "testsrc=size=270x480:rate=30:duration=2",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=44100:cl=stereo",
                "-t",
                "2",
                "-pix_fmt",
                "yuv420p",
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                str(out),
            ],
            check=True,
        )
        return out

    monkeypatch.setattr(sansale_render, "render_file", fake_render)
    seen["root"] = root
    return seen


def queue(factory, storage, photo=None, user=None, kind="sansale-buildpc"):
    user = user or add_user(factory)
    with factory() as db:
        episode = dict(BUILD if kind == "sansale-buildpc" else REVIEW_READY)
        if photo:
            episode["photo"] = photo
        video = Video(
            topic="x",
            knowledge_topic_id=first_topic(db).id,
            created_by_id=user.id,
            kind=kind,
            sansale={"episode": sansale.check_episode(episode, kind), "post_title": "t", "rendered": None},
        )
        if kind == "sansale-review":  # the feature's own picture (a render refuses a feature without one)
            picture = BytesIO()
            Image.new("RGB", (40, 40), "red").save(picture, "PNG")
            storage.save_bytes("test/feature-1.png", picture.getvalue())
            video.sansale["photos"] = {
                "1": {
                    "file": "test/feature-1.png",
                    "width": 40,
                    "height": 40,
                    "transparent": False,
                    "source_url": None,
                    "sha256": "x",
                    "warnings": [],
                }
            }
        db.add(video)
        db.flush()
        job = Job(video_id=video.id, kind="sansale_render", status="running", created_by_id=user.id)
        db.add(job)
        db.commit()
        return video.id, job.id


@needs_ffmpeg
def test_the_job_renders_the_episode_and_keeps_the_mp4_with_its_fingerprint(committed, storage, remotion):  # noqa: F811
    video_id, job_id = queue(committed, storage)
    jobs.run_job(job_id, committed, storage)
    assert job_row(committed, job_id).status == "done", job_row(committed, job_id).error_detail
    with committed() as db:
        video = db.get(Video, video_id)
        assert video.mp4_key and storage.exists(video.mp4_key) and video.thumbnail_key
        expected = sansale.signature(video.sansale["episode"], video.kind)
        assert video.sansale["rendered"] == video.rendered_signature == expected
        assert round(video.mp4_seconds) == 2 and video.qc is not None
    props = remotion["props"]["ep"]
    assert props["id"] == f"Video{video_id}" and props["hook"] == BUILD["hook"] and "photo" not in props
    assert remotion["public"] == []


@needs_ffmpeg
def test_the_product_photo_is_in_public_only_while_the_render_runs(committed, storage, remotion):  # noqa: F811
    with committed() as db:
        user = add_user(committed)
        row = AffiliateProduct(
            knowledge_topic_id=first_topic(db).id,
            name="CPU",
            short_name="CPU",
            tags=[],
            url="https://s.shopee.vn/1",
            shop_name="Shop",
            shop_type="mall",
            rating=4.9,
            sold=1,
            price=1,
            commission_rate=8,
            status="approved",
            created_by_id=user.id,
            image_key="products/1/abc",
        )
        db.add(row)
        db.commit()
        product_id = row.id
    storage.save_bytes(product_images.key_of("products/1/abc", product_images.LARGE), b"RIFFfake")
    try:
        video_id, job_id = queue(committed, storage, photo=product_id, user=user)
        jobs.run_job(job_id, committed, storage)
        assert job_row(committed, job_id).status == "done", job_row(committed, job_id).error_detail
        assert remotion["public"] == [f"photo-job-{job_id}.webp"]
        assert remotion["props"]["ep"]["photo"] == f"photo-job-{job_id}.webp"
        assert list((remotion["root"] / "sansale" / "public").iterdir()) == []  # removed after the render
    finally:
        with committed() as db:
            db.delete(db.get(AffiliateProduct, product_id))
            db.commit()


@needs_ffmpeg
def test_a_product_without_its_picture_fails_the_job_saying_so(committed, storage, remotion):  # noqa: F811
    with committed() as db:
        user = add_user(committed, email="b@doi.vn", name="B")
        row = AffiliateProduct(
            knowledge_topic_id=first_topic(db).id,
            name="CPU2",
            short_name="CPU2",
            tags=[],
            url="https://s.shopee.vn/2",
            shop_name="Shop",
            shop_type="mall",
            rating=4.9,
            sold=1,
            price=1,
            commission_rate=8,
            status="approved",
            created_by_id=user.id,
        )
        db.add(row)
        db.commit()
        product_id = row.id
    try:
        _, job_id = queue(committed, storage, photo=product_id, user=user)
        jobs.run_job(job_id, committed, storage)
        assert job_row(committed, job_id).status == "failed"
        assert "ảnh" in job_row(committed, job_id).error
    finally:
        with committed() as db:
            db.delete(db.get(AffiliateProduct, product_id))
            db.commit()


def test_a_failed_render_leaves_the_video_without_an_mp4(committed, storage, remotion):  # noqa: F811
    remotion["fail"] = True
    video_id, job_id = queue(committed, storage)
    jobs.run_job(job_id, committed, storage)
    job = job_row(committed, job_id)
    assert (job.status, job.error, job.error_detail) == ("failed", "Remotion render lỗi", "boom")
    with committed() as db:
        assert db.get(Video, video_id).mp4_key is None


@needs_ffmpeg
def test_a_review_is_rendered_with_its_own_shape_as_the_template_reads_it(committed, storage, remotion):  # noqa: F811
    video_id, job_id = queue(committed, storage, kind="sansale-review")
    jobs.run_job(job_id, committed, storage)
    assert job_row(committed, job_id).status == "done", job_row(committed, job_id).error_detail
    props = remotion["props"]["ep"]
    assert (
        props["series"] == "review"
        and props["cta"] == REVIEW_READY["cta"]
        and props["review"]["fit"] == ["Game", "Đồ hoạ"]
    )
    assert props["id"] == f"Video{video_id}" and "photo" not in props
    with committed() as db:
        video = db.get(Video, video_id)
        assert video.mp4_key and video.sansale["rendered"] == sansale.signature(video.sansale["episode"], video.kind)


def test_the_render_takes_the_attached_products_uploaded_picture_when_the_episode_names_none(committed, storage):  # noqa: F811
    from reels_api.models import VideoAffiliateProduct

    video_id, _ = queue(committed, storage)
    with committed() as db:
        video = db.get(Video, video_id)
        row = AffiliateProduct(
            knowledge_topic_id=first_topic(db).id,
            name="CPU3",
            short_name="CPU3",
            tags=[],
            url="https://s.shopee.vn/3",
            shop_name="Shop",
            shop_type="mall",
            rating=4.9,
            sold=1,
            price=1,
            commission_rate=8,
            status="approved",
            created_by_id=video.created_by_id,
            image_key="products/3/abc",
        )
        db.add(row)
        db.flush()
        assert sansale_render.photo_product(db, video) is None  # not attached yet
        db.add(VideoAffiliateProduct(video_id=video_id, product_id=row.id))
        db.flush()
        assert sansale_render.photo_product(db, video).id == row.id
        db.rollback()


def test_the_cover_second_is_the_settled_hook_after_the_intro():
    from types import SimpleNamespace

    from reels_api import sansale_render, sansale_voice

    episode = sansale.check_episode(BUILD, "sansale-buildpc", draft=True)
    video = SimpleNamespace(kind="sansale-buildpc", sansale={"episode": episode}, voice=None, narration=None)
    plan = sansale_voice.timeline(episode, None)
    intro = sum(item["frames"] for item in plan["intro"]) / sansale_voice.FPS
    assert sansale_render.cover_second(video) == round(intro + sansale_render.THUMBNAIL_AT, 2)
    assert sansale_render.cover_second(SimpleNamespace(kind="topic", sansale=None)) is None
