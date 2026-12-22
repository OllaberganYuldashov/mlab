"""AI-10 (#728): yordam darajasi — ustoz qanchalik ochiq yordam berishini server hisoblaydi.

1 — yo'naltiruvchi savol, 2 — muammo joyiga ishora, 3 — psevdokod, 4 — qisman kod. Yuqoriroq daraja
qadamdagi xatolar soni **yoki** qadamda o'tgan vaqt bo'yicha ochiladi; AI rejimi (AI-01) yuqori
chegarani belgilaydi. Talaba darajani so'ramaydi va so'rovda yubora olmaydi: "Yana yordam" keyingi
savolni beradi, u esa shu yerda hisoblangan darajada javob oladi.

Vaqt — server soati (`LiveStatus.step_since`). Xatolarni brauzer yuboradi (MON-06), talaba uni
sun'iy oshira oladi: rasmiy ballga ta'siri yo'q, o'qituvchi xato va savollar sonini ko'radi, yechim
sizishini esa `leak` alohida to'sadi (maslahat zinapoyasidagi kabi, `apps.grading.hints`).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from apps.courses.models import AiMode
from config.api import api_datetime

FIRST, LAST = 1, 4
# daraja -> (qadamdagi xatolar, qadamdagi vaqt): bittasi yetarli
UNLOCK = {
    2: (1, timedelta(minutes=3)),
    3: (3, timedelta(minutes=8)),
    4: (5, timedelta(minutes=15)),
}
MODE_CAP = {AiMode.GUIDE: 2, AiMode.EXPLAIN: 3, AiMode.FULL: 4}
CODE_LINES = {1: 0, 2: 0, 3: 0, 4: 5}  # javobdagi kod qatorlari chegarasi


@dataclass(frozen=True)
class Help:
    level: int
    next_level: int | None = None  # None — rejim chegarasiga yetgan
    next_at: datetime | None = None  # None — vaqt sanog'i boshlanmagan (qadam ochilmagan)
    errors_left: int = 0

    def payload(self) -> dict[str, Any]:
        return {
            "level": self.level,
            "next": None
            if self.next_level is None
            else {
                "level": self.next_level,
                "available_at": api_datetime(self.next_at),
                "errors_left": self.errors_left,
            },
        }


def without_lab(mode: AiMode) -> Help:
    """Mavzuda laboratoriya yo'q: yashiriladigan yechim ham, sanaladigan qadam ham yo'q."""
    return Help(MODE_CAP[mode])


def help_level(mode: AiMode, errors: int, since: datetime | None, now: datetime) -> Help:
    """Ochilgan eng yuqori daraja. `since` — talaba shu qadamga kelgan vaqt (`None` — kelmagan)."""
    cap = MODE_CAP[mode]
    level = FIRST
    for candidate, (fails, wait) in UNLOCK.items():
        if errors >= fails or (since is not None and now - since >= wait):
            level = candidate
    if level >= cap:
        return Help(cap)
    fails, wait = UNLOCK[level + 1]
    return Help(level, level + 1, None if since is None else since + wait, fails - errors)
