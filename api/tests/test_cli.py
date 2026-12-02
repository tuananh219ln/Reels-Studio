import os
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import PASSWORD, make_user
from sqlalchemy import create_engine, func, select

from reels_api import cli
from reels_api.cli import create_or_reset_user
from reels_api.config import ConfigError
from reels_api.models import Session, User
from reels_api.security import verify_password
from reels_api.sessions import start_session

API_DIR = Path(__file__).resolve().parents[1]


def answers(*values):
    queue = list(values)
    return lambda prompt: queue.pop(0)


def test_new_user_is_active_without_forced_change(db, capsys):
    ask = answers("  Chu@Doi.VN ", "", "  Nguyễn Văn Chủ ")
    secret = answers("ngan", "dung-mat-khau-1", "khac-hoan-toan", "dung-mat-khau-1", "dung-mat-khau-1")

    assert create_or_reset_user(db, ask, secret) == 0

    user = db.scalar(select(User).where(User.email == "chu@doi.vn"))
    assert (user.name, user.is_active, user.must_change_password, user.created_by_id) == (
        "Nguyễn Văn Chủ",
        True,
        False,
        None,
    )
    assert verify_password("dung-mat-khau-1", user.password_hash)
    err = capsys.readouterr().err
    assert "Tên phải từ 1 đến 60 ký tự" in err
    assert "Mật khẩu phải có ít nhất 8 ký tự" in err
    assert "hai lần nhập mật khẩu không khớp" in err


def test_invalid_email_is_asked_again(db, capsys):
    ask = answers("abc", "chu@doi.vn", "Chủ")
    assert create_or_reset_user(db, ask, answers("dung-mat-khau-1", "dung-mat-khau-1")) == 0
    assert "Email không hợp lệ" in capsys.readouterr().err


def test_existing_email_resets_password_reenables_and_signs_out(db):
    user = make_user(db, must_change=True, active=False)
    start_session(db, user)
    db.commit()

    code = create_or_reset_user(db, answers("AN@doi.vn", "c"), answers("khoi-phuc-123", "khoi-phuc-123"))

    assert code == 0
    db.refresh(user)
    assert (user.name, user.is_active, user.must_change_password) == ("Nguyễn Văn An", True, False)
    assert verify_password("khoi-phuc-123", user.password_hash)
    assert db.scalar(select(func.count()).select_from(Session)) == 0


def test_declining_the_reset_changes_nothing(db):
    user = make_user(db, active=False)
    code = create_or_reset_user(db, answers("an@doi.vn", "k"), answers())
    assert code == 1
    db.refresh(user)
    assert user.is_active is False
    assert verify_password(PASSWORD, user.password_hash)


class Terminal:
    def isatty(self):
        return True


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (ConfigError("Chưa cấu hình DATABASE_URL"), "Lỗi: Chưa cấu hình DATABASE_URL"),
        (None, "Lỗi: không kết nối được cơ sở dữ liệu"),
        (EOFError(), "Đã huỷ, không thay đổi gì."),
    ],
    ids=["no-config", "database-down", "eof"],
)
def test_main_reports_setup_problems_in_vietnamese(monkeypatch, capsys, failure, message):
    monkeypatch.setattr(sys, "stdin", Terminal())
    dead = create_engine("postgresql+psycopg://x:y@127.0.0.1:1/none", connect_args={"connect_timeout": 2})

    def engine():
        if isinstance(failure, ConfigError):
            raise failure
        return dead

    def ask(prompt):
        if isinstance(failure, EOFError):
            raise failure
        return "an@doi.vn"

    monkeypatch.setattr(cli, "get_engine", engine)
    assert cli.main(["create-user"], ask=ask, ask_secret=ask) == 1
    err = capsys.readouterr().err
    assert message in err
    assert "Traceback" not in err


def run_cli(*args):
    result = subprocess.run(
        [sys.executable, "-m", "reels_api", *args],
        input="",
        capture_output=True,
        cwd=API_DIR,
        timeout=60,
        env={**os.environ, "PYTHONIOENCODING": ""},
    )
    return result.returncode, result.stderr.decode("utf-8")


def test_without_a_terminal_it_fails_in_vietnamese_instead_of_hanging():
    code, err = run_cli("create-user")
    assert code == 2
    assert "Lỗi: lệnh này cần chạy trong terminal để nhập mật khẩu ẩn" in err
    assert "Traceback" not in err


@pytest.mark.parametrize("args", [[], ["create_user"]])
def test_unknown_or_missing_command_fails_in_vietnamese(args):
    code, err = run_cli(*args)
    assert code == 2
    assert "Lỗi: lệnh không hợp lệ. Dùng: python -m reels_api create-user" in err
    assert "usage" not in err.lower()


def test_set_director_turns_the_flag_on_and_off(db, capsys):
    make_user(db, email="giamdoc@doi.vn")
    assert cli.set_director(db, " GiamDoc@Doi.vn ", True) == 0
    assert db.scalar(select(User.is_director).where(User.email == "giamdoc@doi.vn")) is True
    assert cli.set_director(db, "giamdoc@doi.vn", False) == 0
    assert db.scalar(select(User.is_director).where(User.email == "giamdoc@doi.vn")) is False


def test_set_director_refuses_an_unknown_email(db, capsys):
    assert cli.set_director(db, "khong-co@doi.vn", True) == 1
    assert "chưa có người dùng" in capsys.readouterr().err
