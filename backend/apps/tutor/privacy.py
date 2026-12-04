"""AI-04: provayderga shaxsiy ma'lumot ketmasin.

Server so'rovga hech qachon FIO, Hemis ID yoki email qo'shmaydi (`TutorPrompt` da bunday
maydon yo'q).
Talaba ularni savol yoki kod izohiga o'zi yozgan bo'lsa ham — yuborishdan oldin almashtiriladi:
o'z FIO qismlari (butun so'z, katta-kichik harfdan qat'i nazar), o'z Hemis ID'si, har qanday email.
Pastki chiziq ham so'z chegarasi (`qodirov_bekzod`); Hemis ID bo'sh joy yoki chiziqcha bilan ham.
Bu — eng yaxshi urinish (best-effort): qo'shimchali shakl ("Bekzodman"), kirill yozuvi yoki
transliteratsiya varianti tozalanmaydi; asosiy himoya — server o'zi shaxsiy maydon qo'shmaydi.
"""

from __future__ import annotations

import re

from apps.accounts.models import User

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_MIN_NAME_PART = 2
# Harf yoki raqam emas (pastki chiziq — chegara): `\w` `_` ni so'z belgisi deb hisoblaydi.
_BEFORE = r"(?<![^\W_])"
_AFTER = r"(?![^\W_])"


def _name_parts(full_name: str) -> list[str]:
    parts = {p.strip(".,'\"()") for p in full_name.split()}
    return sorted((p for p in parts if len(p) >= _MIN_NAME_PART), key=len, reverse=True)


def redact(text: str, user: User) -> str:
    if not text:
        return text
    text = _EMAIL.sub("[email]", text)
    if user.hemis_id:
        loose = r"[\s-]?".join(re.escape(ch) for ch in user.hemis_id)
        text = re.sub(loose, "[id]", text)
    for part in _name_parts(user.full_name):
        text = re.sub(rf"{_BEFORE}{re.escape(part)}{_AFTER}", "[ism]", text, flags=re.IGNORECASE)
    return text
