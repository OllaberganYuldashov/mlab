"""AI-04: provayderga shaxsiy ma'lumot ketmasin.

Server so'rovga hech qachon FIO, Hemis ID yoki email qo'shmaydi (`TutorPrompt` da bunday
maydon yo'q).
Talaba ularni savol yoki kod izohiga o'zi yozgan bo'lsa ham — yuborishdan oldin almashtiriladi:
o'z FIO qismlari (butun so'z, katta-kichik harfdan qat'i nazar), o'z Hemis ID'si, har qanday email.
Pastki chiziq ham so'z chegarasi (`qodirov_bekzod`); Hemis ID bo'sh joy yoki chiziqcha bilan ham.
#411: har qanday 12 xonali raqam (boshqa talabaning Hemis ID'si) → `[id]`, telefon (+998 yoki
mahalliy `90 123 45 67`) → `[tel]`; ismdagi apostrof har qanday variantda mos keladi; Python
kalit so'zi bo'lgan ism qismi (`Is`, `As`) kodni buzmaslik uchun olinmaydi.
Bu — eng yaxshi urinish (best-effort): qo'shimchali shakl ("Bekzodman"), kirill yozuvi yoki
transliteratsiya varianti tozalanmaydi; asosiy himoya — server o'zi shaxsiy maydon qo'shmaydi.
"""

from __future__ import annotations

import keyword
import re

from apps.accounts.models import User

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Telefon: +998 XX XXX XX XX (ajratgichlar ixtiyoriy) yoki mahalliy `90 123 45 67`
# (mahalliyda ajratgich shart — koddagi oddiy sonlar tegilmasin).
_PHONE = re.compile(
    r"(?<![\w.])(?:\+?998[\s-]?\(?\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}"
    r"|\(?\d{2}\)?[\s-]\d{3}[\s-]\d{2}[\s-]\d{2})(?!\d)"
)
# Hemis ID shaklidagi har qanday 12 xonali raqam (bo'sh joy/chiziqcha bilan ham); kasr qismi emas.
_ANY_ID = re.compile(r"(?<![\d.])\d(?:[\s-]?\d){11}(?!\d)")
# O'zbek apostrofi variantlari (U+0027, U+02BB, U+02BC, U+2018, U+2019, U+0060):
# ismda bittasi bo'lsa — matnda istalgani mos keladi.
_APOSTROPHES = "'ʻʼ‘’`"
_APOSTROPHE = f"[{_APOSTROPHES}]"
_MIN_NAME_PART = 2
# Harf yoki raqam emas (pastki chiziq — chegara): `\w` `_` ni so'z belgisi deb hisoblaydi.
_BEFORE = r"(?<![^\W_])"
_AFTER = r"(?![^\W_])"


def _name_parts(full_name: str) -> list[str]:
    parts = {p.strip(f'.,"(){_APOSTROPHES}') for p in full_name.split()}
    return sorted(
        (
            p
            for p in parts
            if len(p) >= _MIN_NAME_PART
            and not keyword.iskeyword(p.lower())
            and not keyword.issoftkeyword(p.lower())
        ),
        key=len,
        reverse=True,
    )


def _name_pattern(part: str) -> str:
    return _APOSTROPHE.join(re.escape(piece) for piece in re.split(_APOSTROPHE, part))


def redact(text: str, user: User) -> str:
    if not text:
        return text
    text = _EMAIL.sub("[email]", text)
    if user.hemis_id:
        loose = r"[\s-]?".join(re.escape(ch) for ch in user.hemis_id)
        text = re.sub(loose, "[id]", text)
    text = _PHONE.sub("[tel]", text)
    text = _ANY_ID.sub("[id]", text)
    for part in _name_parts(user.full_name):
        pattern = rf"{_BEFORE}{_name_pattern(part)}{_AFTER}"
        text = re.sub(pattern, "[ism]", text, flags=re.IGNORECASE)
    return text
