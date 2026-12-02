import argparse
import getpass
import sys
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import sessionmaker

from .config import ConfigError
from .db import get_engine
from .models import User
from .rules import RuleError, check_password, clean_email, clean_name
from .security import hash_password
from .sessions import revoke_sessions

Ask = Callable[[str], str]


class _VietnameseParser(argparse.ArgumentParser):
    def error(self, message: str):
        # argparse's own usage errors are English; keep every CLI error Vietnamese.
        print(
            "Lỗi: lệnh không hợp lệ. Dùng: python -m reels_api create-user | set-director | worker | seed-media-tags | storage-report | media-cleanup",
            file=sys.stderr,
        )
        sys.exit(2)


def main(argv: list[str] | None = None, ask: Ask = input, ask_secret: Ask = getpass.getpass) -> int:
    # Piped output on Windows defaults to the ANSI code page, which cannot encode Vietnamese.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")

    parser = _VietnameseParser(prog="reels_api", description="Công cụ quản trị Reels Studio.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "create-user",
        help="tạo người dùng; với email đã có thì đặt lại mật khẩu, kích hoạt lại và đăng xuất mọi phiên",
    )
    director = commands.add_parser(
        "set-director", help="đặt hoặc bỏ quyền giám đốc (lập và quản lý phòng) của một email"
    )
    director.add_argument("email")
    director.add_argument("--off", action="store_true", help="bỏ quyền giám đốc")
    commands.add_parser("worker", help="chạy worker nhận job (viết kịch bản, render)")
    # Started by the worker for each job, in its own process group; not meant to be run by hand.
    run_job = commands.add_parser("run-job")
    run_job.add_argument("job_id", type=int)
    node = commands.add_parser("node", help="chạy máy render: nhận job render và cảnh động từ máy chủ qua HTTPS")
    node.add_argument("--server", help="địa chỉ web, ví dụ https://reels.example.com (hoặc REELS_SERVER)")
    node.add_argument("--token", help="token của máy trên Cài đặt › Máy render (hoặc REELS_NODE_TOKEN)")
    node.add_argument("--once", action="store_true", help="nhận một lượt rồi thoát (để thử)")
    seed = commands.add_parser(
        "seed-media-tags",
        help="gắn thẻ một lần cho ảnh Già Mà Khỏe trong Kho tư liệu, theo tên file (chạy lại không nhân đôi)",
    )
    seed.add_argument("--dry-run", action="store_true", help="chỉ in việc sẽ làm, không ghi gì")
    clean = commands.add_parser(
        "clean-video-names",
        help='dọn tên video bị chồng "(copy) (copy) (xáo N)"; mặc định chỉ in thay đổi, thêm --apply để ghi',
    )
    clean.add_argument("--apply", action="store_true", help="ghi thay đổi vào cơ sở dữ liệu")
    commands.add_parser("storage-report", help="báo cáo dung lượng file video theo loại và theo ngày đăng (chỉ đọc)")
    cleanup = commands.add_parser(
        "media-cleanup",
        help="dọn media của video đã đăng quá hạn; mặc định chỉ in việc sẽ làm, thêm --apply để xoá file",
    )
    cleanup.add_argument("--apply", action="store_true", help="xoá file thật")
    args = parser.parse_args(argv)

    if args.command == "node":
        from .node import main as node_main

        return node_main(args.server, args.token, args.once)
    if args.command == "worker":
        from .worker import main as worker_main

        return worker_main()
    if args.command == "run-job":
        from .worker import run_job_command

        return run_job_command(args.job_id)
    if args.command == "set-director":
        return set_director_command(args.email, not args.off)
    if args.command == "seed-media-tags":
        return seed_media_tags(args.dry_run)
    if args.command == "media-cleanup":
        return media_cleanup_command(not args.apply)
    if args.command == "storage-report":
        return storage_report()
    if args.command == "clean-video-names":
        return clean_video_names(not args.apply)

    if sys.stdin is None or not sys.stdin.isatty():
        print("Lỗi: lệnh này cần chạy trong terminal để nhập mật khẩu ẩn", file=sys.stderr)
        return 2
    try:
        with sessionmaker(get_engine(), expire_on_commit=False)() as db:
            return create_or_reset_user(db, ask, ask_secret)
    except (EOFError, KeyboardInterrupt):
        print("\nĐã huỷ, không thay đổi gì.", file=sys.stderr)
        return 1
    except ConfigError as err:
        print(f"Lỗi: {err}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print(
            "Lỗi: không kết nối được cơ sở dữ liệu. Postgres đã chạy chưa (docker compose up -d postgres)?",
            file=sys.stderr,
        )
        return 1


def set_director_command(email: str, on: bool) -> int:
    try:
        with sessionmaker(get_engine(), expire_on_commit=False)() as db:
            return set_director(db, email, on)
    except (ConfigError, SQLAlchemyError) as err:
        print(f"Lỗi: {err}", file=sys.stderr)
        return 1


def set_director(db: DbSession, email: str, on: bool) -> int:
    try:
        email = clean_email(email)
    except RuleError as err:
        print(f"Lỗi: {err.message}", file=sys.stderr)
        return 1
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        print(f"Lỗi: chưa có người dùng {email}", file=sys.stderr)
        return 1
    user.is_director = on
    db.commit()
    print(f"Đã {'đặt' if on else 'bỏ'} quyền giám đốc của {email}.")
    return 0


def create_or_reset_user(db: DbSession, ask: Ask, ask_secret: Ask) -> int:
    email = _ask_valid(ask, "Email: ", clean_email)
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        name = _ask_valid(ask, "Tên: ", clean_name)
        password = _ask_password(ask_secret)
        db.add(
            User(
                email=email,
                name=name,
                password_hash=hash_password(password),
                is_active=True,
                must_change_password=False,
            )
        )
        db.commit()
        print(f"Đã tạo người dùng {email}.")
        return 0

    answer = ask(f"Email {email} đã có. Đặt mật khẩu mới, kích hoạt lại và đăng xuất mọi phiên? (c/k): ")
    if answer.strip().lower() not in {"c", "co", "có", "y", "yes"}:
        print("Không thay đổi gì.", file=sys.stderr)
        return 1
    password = _ask_password(ask_secret)
    # The password typed here is the real one, so no forced change; the name is kept.
    user.password_hash = hash_password(password)
    user.is_active = True
    user.must_change_password = False
    revoke_sessions(db, user.id)
    db.commit()
    print(f"Đã đặt lại mật khẩu và kích hoạt lại {email}.")
    return 0


def _ask_valid(ask: Ask, prompt: str, clean: Callable[[str], str]) -> str:
    while True:
        try:
            return clean(ask(prompt))
        except RuleError as err:
            print(f"Lỗi: {err.message}", file=sys.stderr)


def _ask_password(ask_secret: Ask) -> str:
    while True:
        password = ask_secret("Mật khẩu (ẩn): ")
        try:
            check_password(password)
        except RuleError as err:
            print(f"Lỗi: {err.message}", file=sys.stderr)
            continue
        if ask_secret("Nhập lại mật khẩu: ") != password:
            print("Lỗi: hai lần nhập mật khẩu không khớp", file=sys.stderr)
            continue
        return password


def clean_video_names(dry_run: bool) -> int:
    """The one-off cleanup of piled-up copy suffixes (video_name_cleanup.py), with a line per video."""
    from .video_name_cleanup import apply

    try:
        with sessionmaker(get_engine(), expire_on_commit=False)() as db:
            for line in apply(db, dry_run=dry_run):
                print(line)
    except ConfigError as err:
        print(f"Lỗi: {err}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("Lỗi: không kết nối được cơ sở dữ liệu", file=sys.stderr)
        return 1
    return 0


def media_cleanup_command(dry_run: bool) -> int:
    """The worker's nightly round by hand (media_cleanup.py): up to its batch of due videos, a line for each."""
    from . import media_cleanup

    try:
        lines = media_cleanup.run_round(sessionmaker(get_engine(), expire_on_commit=False), dry_run)
    except ConfigError as err:
        print(f"Lỗi: {err}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("Lỗi: không kết nối được cơ sở dữ liệu", file=sys.stderr)
        return 1
    print("\n".join(lines) if lines else "Không có video nào đến hạn dọn media")
    return 0


def storage_report() -> int:
    """Read only: the storage volume's video files by kind and by last post (storage_report.py)."""
    from datetime import UTC, datetime

    from . import config
    from .storage_report import report

    try:
        with sessionmaker(get_engine(), expire_on_commit=False)() as db:
            for line in report(db, config.storage_dir(), datetime.now(UTC)):
                print(line)
    except ConfigError as err:
        print(f"Lỗi: {err}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("Lỗi: không kết nối được cơ sở dữ liệu", file=sys.stderr)
        return 1
    return 0


def seed_media_tags(dry_run: bool) -> int:
    """The one-off tags of the Già Mà Khỏe photos (media_tag_seed.py), with a line per photo."""
    from .media_tag_seed import apply

    try:
        with sessionmaker(get_engine(), expire_on_commit=False)() as db:
            for line in apply(db, dry_run=dry_run):
                print(line)
    except ConfigError as err:
        print(f"Lỗi: {err}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("Lỗi: không kết nối được cơ sở dữ liệu", file=sys.stderr)
        return 1
    return 0
