"""Reading a member's private Google Sheet with the team's service account (a Google "robot" account each member shares
their sheet with, as Viewer). Read only: the scope asked for cannot write. Called only from the worker; the api reads
nothing but the account's address, to show whom to share with.

The service account signs a short-lived JWT with its private key and trades it for an access token at the key's own
`token_uri` (OAuth 2.0 for service accounts), then reads the tab through the Sheets API's `values.get`."""

import base64
import binascii
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

from . import config

SCOPE = "https://www.googleapis.com/auth/spreadsheets.readonly"
REQUEST_TIMEOUT = 20
MAX_ANSWER_BYTES = 10_000_000
SHEET_IN_LINK = re.compile(r"/spreadsheets/d/([A-Za-z0-9_-]{20,})")
BARE_ID = re.compile(r"^[A-Za-z0-9_-]{20,}$")
BAD_KEY = "Khoá Google trên máy chủ không đọc được: chủ máy chủ dán lại GOOGLE_SERVICE_ACCOUNT_JSON"


class SheetsError(Exception):
    """`message` is shown to members, `detail` is diagnostic."""

    def __init__(self, message: str, detail: str = ""):
        super().__init__(message)
        self.message = message
        self.detail = detail


@dataclass(frozen=True)
class Account:
    email: str
    token_uri: str
    private_key: str = field(repr=False)


# A cell as the sheet shows it and as it holds it: (raw value, formatted text).
Cell = tuple[object, str]


def account() -> Account | None:
    """The team's service account; None when the server has no key. Raises SheetsError when the key cannot be read."""
    raw = config.google_service_account_json()
    if not raw:
        return None
    try:
        text = raw if raw.lstrip().startswith("{") else base64.b64decode("".join(raw.split()), validate=True).decode()
        data = json.loads(text)
        return Account(str(data["client_email"]), str(data["token_uri"]), str(data["private_key"]))
    except (ValueError, KeyError, TypeError, binascii.Error):
        raise SheetsError(BAD_KEY) from None


def spreadsheet_id(link: str) -> str | None:
    """The spreadsheet a pasted link (or a bare id) names."""
    link = link.strip()
    found = SHEET_IN_LINK.search(link)
    if found:
        return found.group(1)
    return link if BARE_ID.match(link) else None


def _encoded(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _assertion(robot: Account, at: int) -> str:
    header = {"alg": "RS256", "typ": "JWT"}
    claims = {"iss": robot.email, "scope": SCOPE, "aud": robot.token_uri, "iat": at, "exp": at + 3600}
    signed = f"{_encoded(json.dumps(header).encode())}.{_encoded(json.dumps(claims).encode())}"
    try:
        key = serialization.load_pem_private_key(robot.private_key.encode(), password=None)
        signature = key.sign(signed.encode(), padding.PKCS1v15(), hashes.SHA256())
    except (ValueError, TypeError, AttributeError):
        raise SheetsError(BAD_KEY) from None
    return f"{signed}.{_encoded(signature)}"


def _json(request: urllib.request.Request) -> dict:
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
        return json.loads(response.read(MAX_ANSWER_BYTES))


def _token(robot: Account) -> str:
    form = {
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": _assertion(robot, int(time.time())),
    }
    request = urllib.request.Request(robot.token_uri, data=urllib.parse.urlencode(form).encode(), method="POST")
    try:
        return str(_json(request)["access_token"])
    except urllib.error.HTTPError as err:
        raise SheetsError(
            "Google không nhận khoá của máy chủ: chủ máy chủ kiểm tra key còn dùng được không", f"HTTP {err.code}"
        ) from None
    except (OSError, ValueError, KeyError) as err:
        raise SheetsError("Không kết nối được Google, sẽ thử lại sau", str(err)) from None


def _refusal(err: urllib.error.HTTPError, robot: Account, tab: str) -> SheetsError:
    detail = err.read(2000).decode(errors="replace")
    if err.code == 403 and "SERVICE_DISABLED" in detail:
        message = "Google Sheets API chưa được bật cho project của khoá trên máy chủ"
    elif err.code == 403:
        message = f"Chưa đọc được sheet: hãy Chia sẻ sheet cho {robot.email} với quyền Người xem"
    elif err.code == 404:
        message = "Không tìm thấy sheet này, kiểm tra lại link"
    elif err.code == 400:
        # Also what Google answers for an .xlsx file kept on Drive, which this API cannot read.
        message = f"Không đọc được tab “{tab}”: kiểm tra tên tab, và sheet phải là Google Trang tính (không phải .xlsx)"
    elif err.code == 429:
        message = "Google đang giới hạn số lần đọc, sẽ thử lại sau"
    else:
        message = "Google đang lỗi, sẽ thử lại sau"
    return SheetsError(message, f"HTTP {err.code} {detail[:300]}")


def read(sheet: str, tab: str) -> list[list[Cell]]:
    """The tab's rows, the header row first; trailing empty cells and rows are left out, as Google leaves them out.
    Raises SheetsError."""
    robot = account()
    if robot is None:
        raise SheetsError("Máy chủ chưa có khoá Google (GOOGLE_SERVICE_ACCOUNT_JSON)")
    headers = {"Authorization": f"Bearer {_token(robot)}"}
    cells = urllib.parse.quote("'{}'".format(tab.replace("'", "''")), safe="")
    base = f"{config.google_sheets_api_url()}/v4/spreadsheets/{urllib.parse.quote(sheet, safe='')}/values/{cells}"
    grids = []
    # Twice: numbers as held (a price shown "179.000" or "179,000" is 179000 either way), and the text as shown (a
    # percent cell holds 0.05 and shows "5%").
    for render in ("UNFORMATTED_VALUE", "FORMATTED_VALUE"):
        request = urllib.request.Request(f"{base}?valueRenderOption={render}", headers=headers)
        try:
            values = _json(request).get("values") or []
        except urllib.error.HTTPError as err:
            raise _refusal(err, robot, tab) from None
        except (OSError, ValueError) as err:
            raise SheetsError("Không kết nối được Google, sẽ thử lại sau", str(err)) from None
        grids.append(values)
    raw, shown = grids
    rows = []
    for index, texts in enumerate(shown):
        held = raw[index] if index < len(raw) else []
        rows.append([(held[at] if at < len(held) else "", str(text)) for at, text in enumerate(texts)])
    return rows
