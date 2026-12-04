"""AI-04: provayderga shaxsiy ma'lumot ketmasin.

Server so'rovga hech qachon FIO, Hemis ID yoki email qo'shmaydi (`TutorPrompt` da bunday
maydon yo'q).
Talaba ularni savol yoki kod izohiga o'zi yozgan bo'lsa ham — yuborishdan oldin almashtiriladi:
o'z FIO qismlari (butun so'z, katta-kichik harfdan qat'i nazar), o'z Hemis ID'si, har qanday email.
Cheklov: qo'shimchali shakl ("Bekzodman") butun so'z emas — tozalanmaydi.
"""

from __future__ import annotations

import re

from apps.accounts.models import User

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_MIN_NAME_PART = 2


def _name_parts(full_name: str) -> list[str]:
    parts = {p.strip(".,'\"()") for p in full_name.split()}
    return sorted((p for p in parts if len(p) >= _MIN_NAME_PART), key=len, reverse=True)


def redact(text: str, user: User) -> str:
    if not text:
        return text
    text = _EMAIL.sub("[email]", text)
    if user.hemis_id:
        text = text.replace(user.hemis_id, "[id]")
    for part in _name_parts(user.full_name):
        text = re.sub(rf"(?<!\w){re.escape(part)}(?!\w)", "[ism]", text, flags=re.IGNORECASE)
    return text
