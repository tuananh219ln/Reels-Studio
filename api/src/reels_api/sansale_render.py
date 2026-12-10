"""The `sansale_render` job: a "Săn Sale" video's episode (videos.sansale) rendered by Remotion (remotion/sansale/),
then given its finish by postfx.sh (bloom, vignette, loudness), and kept as the video's MP4 like any render.

The worker image carries Node, the pinned Remotion packages and the Chrome Remotion needs (api/Dockerfile.worker);
fonts and sounds are in the repo (remotion/sansale/public), so a render needs no network. The product's photo, when the
episode names one (`photo`, a stock product id), is copied from the app's own storage into public/ for the render and
removed after it. `python -m reels_api.sansale_render <folder>` renders a sample episode (Mau01, or the id given as a second
argument) into <folder>/<id>.mp4; CI runs it in the built worker image and keeps the MP4s as an artifact.
"""

import json
import logging
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image
from sqlalchemy.orm import Session as DbSession

from reels_render.ffmpeg import find_tools, probe

from . import affiliate, product_images, qc, sansale, sansale_intro, sansale_photos, sansale_voice
from .models import AffiliateProduct, Job, Video
from .sessions import now
from .storage import DirectoryStorage
from .videos import new_key

log = logging.getLogger(__name__)

RENDER_SECONDS = 12 * 60  # under the worker's job limit, so a stuck render fails with its own message
COMPOSITION = "Mau01"  # any composition of the template: the episode comes in as props and replaces its own
THUMBNAIL_AT = (
    2.0  # seconds into the hook: all three lines are in place (the hook runs 2.6 s); also the platforms' cover
)
JOB_KIND = "sansale_render"
PHOTO_PREFIX = "photo-job-"


class SansaleRenderError(Exception):
    def __init__(self, message: str, detail: str = ""):
        super().__init__(message)
        self.message, self.detail = message, detail


def template_dir() -> Path:
    """remotion/, found from this file in the repo and from /app in the worker image (the Dockerfile copies it there)."""
    override = os.environ.get("REMOTION_DIR")
    if override:
        return Path(override)
    for parent in Path(__file__).resolve().parents:
        if (parent / "remotion" / "sansale" / "postfx.sh").exists():
            return parent / "remotion"
    raise SansaleRenderError("Không tìm thấy khuôn Remotion trong image worker")


def props_of(
    video: Video,
    photo: str | None,
    sound: dict | None = None,
    own: dict[str, dict] | None = None,
    photo_aspect: float | None = None,
) -> dict:
    """The template's `Episode` for this video: the stored episode, an id, the pictures as file names in public/, and
    what the template reads of the sound (`sansale_voice.render_inputs`: the scenes' frames, the voice lines, the music).
    The voice block itself is the api's (what is said); the template gets the lines already made. `own` is the member's
    pictures by media id: {file, transparent, aspect}. A scene with a pointer `point` also needs its picture's width over
    height (`aspect`, `photoAspect`) to find the spot; `photo_aspect` is the stock picture's."""
    hidden = ("photo", "priced_at", "voice", "photo_media", "photo_query")
    stored = video.sansale["episode"]
    if not sansale_intro.keys(stored):
        hidden += ("intro",)
    episode = {key: value for key, value in stored.items() if key not in hidden}
    episode["id"] = f"Video{video.id}"
    if photo:
        episode["photo"] = photo
    own = own or {}
    if main := own.get(str(stored.get("photo_media"))):
        episode["photo"], episode["photoTransparent"] = main["file"], main["transparent"]
    if "point" in episode:
        if aspect := (main["aspect"] if main else photo_aspect):
            episode["photoAspect"] = aspect
        else:
            del episode["point"]
    # The progress board shows the picture too, in the episodes made since it could be the member's own.
    if episode.get("photo") and (main or stored.get("feature_mode") == "own_photo"):
        episode["boardPhoto"] = True
    if features := stored.get("features"):
        episode["features"] = []
        for item in features:
            shown = {k: v for k, v in item.items() if k not in ("id", "photo_media", "photo_query")}
            if mine := own.get(str(item.get("photo_media"))):
                shown["photo"], shown["transparent"] = mine["file"], mine["transparent"]
                if mine.get("video"):
                    shown["video"], shown["videoSeconds"] = True, mine["videoSeconds"]
                if "point" in shown:
                    shown["aspect"] = mine["aspect"]
            else:
                shown.pop("point", None)
            episode["features"].append(shown)
    return {"ep": {**episode, **(sound or {})}}


def photo_product(db: DbSession, video: Video) -> AffiliateProduct | None:
    """The product whose picture the video shows: the one the episode names, else the first attached product that has
    a stored picture (a photo uploaded after the episode was made still reaches the video). None: no photo, the
    template keeps its drawing."""
    named = video.sansale["episode"].get("photo")
    if named is not None:
        return db.get(AffiliateProduct, named)
    return next((p for p in affiliate.products_of(db, video.id) if p.image_key), None)


def copy_photo(db: DbSession, storage: DirectoryStorage, video: Video, public: Path, job_id: int) -> Path | None:
    """The product's large picture beside the template's own files, or None when the episode has no photo (it keeps
    its drawing) or has its own. A product that lost its picture fails the render with the way out, never a silent
    drawing."""
    product = photo_product(db, video)
    if product is None or video.sansale["episode"].get("photo_media") is not None:
        return None
    key = product_images.key_of(product.image_key, product_images.LARGE) if product.image_key else None
    if key is None or not storage.exists(key):
        raise SansaleRenderError(
            "Sản phẩm của tập chưa có ảnh trong kho", "Chọn ảnh khác cho sản phẩm hoặc bỏ ảnh thật"
        )
    return storage.copy_to(key, public / f"{PHOTO_PREFIX}{job_id}.webp")


def copy_own_photos(storage: DirectoryStorage, video: Video, public: Path, job_id: int) -> dict[str, dict]:
    """The member's pictures the episode shows, copied beside the template's files:
    {media id: {file, transparent, aspect}}."""
    episode = video.sansale["episode"]
    named = [episode.get("photo_media"), *(item.get("photo_media") for item in episode.get("features") or [])]
    found: dict[str, dict] = {}
    for media_id in {str(media) for media in named if media is not None}:
        item = sansale_photos.of(video.sansale).get(media_id)
        if item is None or not storage.exists(item["file"]):
            raise SansaleRenderError("Không thấy một ảnh của tập", "Dán lại ảnh rồi render")
        name = f"{PHOTO_PREFIX}{job_id}-{media_id}.{item['file'].rsplit('.', 1)[-1]}"
        storage.copy_to(item["file"], public / name)
        aspect = round(item["width"] / item["height"], 4)
        found[media_id] = {"file": name, "transparent": item["transparent"], "aspect": aspect}
        if item.get("kind") == "video":
            found[media_id] |= {"video": True, "videoSeconds": item["seconds"]}
    return found


def _aspect(picture: Path) -> float:
    try:
        with Image.open(picture) as image:
            return round(image.width / image.height, 4)
    except OSError:
        raise SansaleRenderError("Không đọc được ảnh sản phẩm", "Chọn ảnh khác cho sản phẩm hoặc bỏ điểm chỉ") from None


def _run(argv: list[str], cwd: Path, what: str) -> None:
    try:
        done = subprocess.run(
            argv, cwd=cwd, capture_output=True, text=True, timeout=RENDER_SECONDS, check=False, encoding="utf-8"
        )
    except subprocess.TimeoutExpired:
        raise SansaleRenderError(f"{what} quá lâu, đã dừng") from None
    except FileNotFoundError as err:
        raise SansaleRenderError(f"Thiếu công cụ để {what.lower()}", str(err)) from None
    if done.returncode:
        raise SansaleRenderError(f"{what} lỗi", (done.stderr or done.stdout)[-4000:])


def _remotion_command(root: Path) -> list[str]:
    # The image has no npx (only npm is linked): the CLI is run from the package's own bin.
    cli = root / "node_modules" / ".bin" / "remotion"
    return [str(cli)] if cli.exists() else [shutil.which("npx") or "npx", "remotion"]


def render_cover(props: dict, out: Path) -> Path:
    """The cover image (docs/decisions/2026-12-10-sansale-cover-still.md): Remotion's `Cover` still of `props`, as a JPEG
    at `out`. It shows the same photos as the video, so it is made while they are in public/."""
    root = template_dir()
    props_file = out.with_name("cover-props.json")
    props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    still = out.with_name("cover.png")
    _run(
        [
            *_remotion_command(root),
            "still",
            "sansale/src/index.ts",
            f"Cover-{COMPOSITION}",
            str(still),
            f"--props={props_file}",
            "--public-dir=sansale/public",
            "--log=error",
        ],
        root,
        "Ảnh bìa",
    )
    try:
        with Image.open(still) as image:
            image.convert("RGB").save(out, "JPEG", quality=90)
    except OSError:
        raise SansaleRenderError("Không đọc được ảnh bìa vừa dựng") from None
    return out


def render_file(props: dict, out: Path, photo: Path | None = None) -> Path:
    """Remotion's render of `props`, then postfx.sh over it; the finished MP4 is `out`."""
    root = template_dir()
    raw = out.with_name("raw.mp4")
    props_file = out.with_name("props.json")
    props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    command = _remotion_command(root)
    _run(
        [
            *command,
            "render",
            "sansale/src/index.ts",
            COMPOSITION,
            str(raw),
            f"--props={props_file}",
            "--crf=18",
            "--public-dir=sansale/public",
            "--concurrency=2",
            "--log=error",
        ],
        root,
        "Remotion render",
    )
    _run(["sh", str(root / "sansale" / "postfx.sh"), str(raw), str(out)], root, "Hậu kỳ (postfx)")
    if not out.exists():
        raise SansaleRenderError("Hậu kỳ không tạo ra file video")
    return out


def cover_second(video: Video) -> float | None:
    """Where a platform takes the cover from the MP4 (docs/decisions/2026-12-10-sansale-cover-second.md): the settled
    hook, after the intro. None for a video that is not a Săn Sale one."""
    if video.kind not in sansale.SANSALE_KINDS or not video.sansale:
        return None
    episode = video.sansale["episode"]
    plan = sansale_voice.timeline(episode, sansale_voice.spoken_seconds(video, episode))
    return round(sum(item["frames"] for item in plan["intro"]) / sansale_voice.FPS + THUMBNAIL_AT, 2)


def cover_bytes(storage: DirectoryStorage, video: Video) -> bytes | None:
    """The cover image of a Săn Sale video (its thumbnail) for the platforms that take an image (Facebook, YouTube);
    None for any other video, or one without a thumbnail, which keep the frame they take from the MP4."""
    if video.kind not in sansale.SANSALE_KINDS or not video.thumbnail_key or not storage.exists(video.thumbnail_key):
        return None
    return storage.path(video.thumbnail_key).read_bytes()


def thumbnail(video_file: Path, target: Path, after: float = 0.0) -> bool:
    """A frame of the hook; `after` is what plays before it (the intro)."""
    for at in (after + THUMBNAIL_AT, after):  # a clip shorter than the settled hook gives its start instead
        target.unlink(missing_ok=True)
        done = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-ss",
                str(round(at, 2)),
                "-i",
                str(video_file),
                "-frames:v",
                "1",
                str(target),
            ],
            capture_output=True,
            check=False,
        )
        if done.returncode == 0 and target.exists():
            return True
    return False


def run(db: DbSession, job: Job, storage: DirectoryStorage) -> None:
    from .jobs import work_dir

    video = db.get(Video, job.video_id)
    if video.kind not in sansale.SANSALE_KINDS or not video.sansale:
        raise SansaleRenderError("Video này không phải kiểu Săn Sale")
    episode = video.sansale["episode"]
    if stopped := sansale.blocking(episode, video.kind):
        raise SansaleRenderError(f"Chưa render được: {stopped[0]['message']}")
    folder = work_dir(job.id)
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    photo: Path | None = None
    sound_files: list[Path] = []
    own: dict[str, dict] = {}
    public: Path | None = None
    try:
        public = template_dir() / "sansale" / "public"
        photo = copy_photo(db, storage, video, public, job.id)
        own = copy_own_photos(storage, video, public, job.id)
        try:
            # The lines still to make are made first (only those: a line that is already current costs nothing).
            if sansale_voice.voice_on(episode):
                sansale_voice.make(db, video, storage)
            sound, sound_files = sansale_voice.render_inputs(
                episode,
                sansale_voice.made_files(video, storage) if sansale_voice.voice_on(episode) else None,
                sansale_voice.music_file(video, storage),
                video.music_volume / 100,
                video.music_start or 0.0,
                public,
                job.id,
            )
        except sansale_voice.VoiceError as err:
            raise SansaleRenderError(err.message, err.detail) from None
        signature = sansale.signature(episode, video.kind, sansale_voice.sound_state(video))
        started = time.monotonic()
        # Only a pointer on the stock picture needs its shape.
        pointed = photo is not None and "point" in video.sansale["episode"]
        stock_aspect = _aspect(photo) if pointed else None
        props = props_of(video, photo.name if photo else None, sound, own, stock_aspect)
        output = render_file(props, folder / "video.mp4", photo)
        cover = _try_cover(props, folder / "cover.jpg")
        elapsed = time.monotonic() - started
        seconds = float(probe(find_tools().ffprobe, output)["format"]["duration"])
        measured = qc.measure(output, expect_sound=True)
        save(db, storage, video, output, folder, seconds, elapsed, measured, signature, cover)
        log.info("Job %s rendered %.1fs of sansale video in %.1fs", job.id, seconds, elapsed)
    finally:
        if photo is not None:
            photo.unlink(missing_ok=True)
        for item in own.values():
            (public / item["file"]).unlink(missing_ok=True)
        sansale_voice.cleanup(sound_files)
        shutil.rmtree(folder, ignore_errors=True)


def _try_cover(props: dict, out: Path) -> Path | None:
    """The designed cover, or None: a cover that cannot be made leaves the thumbnail a frame of the hook, the video stands."""
    try:
        return render_cover(props, out)
    except SansaleRenderError as err:
        log.warning(
            "Sansale cover not made, the thumbnail is a frame of the hook: %s %s", err.message, err.detail[-300:]
        )
        return None


def save(
    db: DbSession,
    storage: DirectoryStorage,
    video: Video,
    output: Path,
    folder: Path,
    seconds: float,
    elapsed: float,
    measured: dict | None,
    signature: str,
    cover: Path | None = None,
) -> None:
    """The MP4 (and its cover image, or a frame of it, as thumbnail) becomes the video's, with the fingerprint of the data it shows; the old
    files stay until the new ones are committed."""
    key = new_key(video.id, "video", "mp4")
    storage.save_file(key, output)
    old_mp4, old_thumb = video.mp4_key, video.thumbnail_key
    video.qc = measured
    video.mp4_key, video.mp4_seconds, video.render_seconds = key, seconds, round(elapsed, 1)
    video.rendered_signature, video.rendered_at = signature, now()
    video.sansale = {**video.sansale, "rendered": signature}
    frame = cover
    if frame is None:
        frame = folder / "thumb.jpg"
        episode = video.sansale["episode"]
        plan = sansale_voice.timeline(episode, sansale_voice.spoken_seconds(video, episode))
        if not thumbnail(output, frame, sum(item["frames"] for item in plan["intro"]) / sansale_voice.FPS):
            frame = None
    if frame is not None:
        video.thumbnail_key = new_key(video.id, "thumb", "jpg")
        storage.save_file(video.thumbnail_key, frame)
    db.commit()
    for old, current in ((old_mp4, video.mp4_key), (old_thumb, video.thumbnail_key)):
        if old and old != current:
            storage.delete(old)


FIXTURES = (
    "samples/voice"  # under remotion/sansale: the voice MP3s of the two voice samples (voice-<name>-01.mp3, 02 …)
)


def _main(folder: Path, sample_id: str = COMPOSITION, voice: str = "", music: str = "") -> None:
    """CI's check of the built image: a sample episode of the template (by id, Mau01 by default) through the same code, as
    `<id>.mp4` in `folder`. `voice` is a name of fixture files (`voice-trifuong`: samples/voice/voice-trifuong-01.mp3 … made in
    the app, one per line the sample reads, in order) and the render is `<id>-<name>.mp4`; `music` is an MP3 laid under it as a
    chosen track. It prints the finished sound's length, loudness, loudness range and true peak."""
    root = template_dir() / "sansale"
    samples = json.loads((root / "episodes.json").read_text(encoding="utf-8"))
    sample = next(item for item in samples if item["id"] == sample_id)
    folder.mkdir(parents=True, exist_ok=True)
    name = sample_id
    props: dict = {"ep": sample}
    written: list[Path] = []
    if voice or music:
        episode = {key: value for key, value in sample.items() if key != "voice"}
        made = None
        if voice:
            name = f"{sample_id}-{voice.removeprefix('voice-')}"
            made = sansale_voice.fixture_lines(sample, sorted((root / FIXTURES).glob(f"{voice}-*.mp3")))
        sound, written = sansale_voice.render_inputs(
            sample, made, (root / music) if music else None, 0.25, 0.0, root / "public", 0
        )
        props = {"ep": {**episode, **sound}}
    try:
        out = render_file(props, folder / f"{name}.mp4")
        cover = None if voice or music else render_cover(props, folder / f"{name}-cover.jpg")
    finally:
        sansale_voice.cleanup(written)
    print(f"ok {out.stat().st_size} bytes" + (f", cover {cover.stat().st_size} bytes" if cover else ""))
    print("AUDIO", name, json.dumps(sansale_voice.report(out)))


if __name__ == "__main__":
    _main(Path(sys.argv[1]), *sys.argv[2:5])
