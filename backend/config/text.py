"""NFR-07, LAB-05, COM-01 (#561): matnda saqlab bo'lmaydigan belgilar — bitta umumiy tekshiruv.

PostgreSQL `text`/`jsonb` NUL (`\\x00`) ni saqlamaydi (`DataError`), juftsiz surrogat
(`\\ud800`..`\\udfff`) esa UTF-8 ga kodlanmaydi (`UnicodeEncodeError`) — ikkalasi ham 500 berardi.
JSON parser ularni o'tkazib yuboradi, shuning uchun serializer'siz o'qiladigan matnlar (notebook
kataklari, chat xabari) shu yerda tekshiriladi va 400 `invalid_text` qaytadi.
DRF `CharField` buni o'zi qiladi.
"""

from __future__ import annotations

import re

from rest_framework.exceptions import ErrorDetail, ValidationError

INVALID_TEXT_CODE = "invalid_text"
INVALID_TEXT_MESSAGE = (
    "Matnda saqlab bo'lmaydigan belgi bor (NUL yoki buzilgan Unicode). Uni o'chiring."
)

# To'g'ri juftlangan surrogatlar JSON'dan bitta belgi bo'lib keladi — bu yerda faqat juftsizlari.
_INVALID_CHARS = re.compile("[\x00\ud800-\udfff]")


def has_invalid_chars(value: str) -> bool:
    return _INVALID_CHARS.search(value) is not None


def invalid_text_error(field: str) -> ValidationError:
    """400: `{"code": "invalid_text", "<field>": ["..."]}` — frontend `code` bo'yicha xabar."""
    return ValidationError(
        {
            "code": INVALID_TEXT_CODE,
            field: [ErrorDetail(INVALID_TEXT_MESSAGE, code=INVALID_TEXT_CODE)],
        }
    )


def ensure_valid_text(value: str, field: str) -> str:
    if has_invalid_chars(value):
        raise invalid_text_error(field)
    return value
