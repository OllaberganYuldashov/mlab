"""Guruh reytingi (GAM-04..07, #578; ADR-0013 "Guruh reytingi").

- Ishtirokchilar — guruhning tasdiqlangan a'zolari, davr ichida XP (`SUM(amount)`) > 0 bo'lganlar
  (GAM-06: nofaollar yashirin). Davrlar Asia/Tashkent kunlari bo'yicha: `week` — joriy hafta
  (dushanba-yakshanba), `month` — joriy kalendar oy, `semester` — guruh yaratilgan kundan
  bugungacha.
- Tartib: XP kamayishi; teng XP — bir xil o'rin ("1, 2, 2, 4"), ular ichida ism va ID bo'yicha.
- Maxfiylik (GAM-07): javobda faqat ko'rinadigan ism (FIO), XP va o'rin — Hemis ID, rasm, kontakt
  va ID yo'q. "Reytingdan yashiringan" talaba boshqalarga (o'qituvchiga ham) ko'rinmaydi va
  ularning o'rinlarini band qilmaydi; o'zi esa ro'yxatda o'z o'rnini ko'radi.
- So'rovlar soni guruh hajmiga bog'liq emas: reyting — bitta agregat so'rov; talaba uchun
  "Keyingi laboratoriya" — `topic_progress` (o'zgarmas son) va kirish oynalari.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from django.db.models import BooleanField, Sum, Value
from django.db.models.functions import Coalesce

from apps.accounts.models import User
from apps.gamification.models import GamificationSettings, XpEvent
from apps.gamification.service import xp_day
from apps.reports.progress import topic_progress
from apps.sections.models import AccessWindow, Membership, Section
from apps.sections.windows import window_state

PERIODS = ("week", "month", "semester")
TOP = 3
AROUND = 5


@dataclass(frozen=True)
class Row:
    student_id: int
    name: str
    xp: int
    rank: int = 0

    def as_dict(self, viewer_id: int | None) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "name": self.name,
            "xp": self.xp,
            "is_me": self.student_id == viewer_id,
        }


def period_bounds(period: str, section: Section, today: date) -> tuple[date, date]:
    """Davr chegaralari (ikkalasi ham kiradi), Asia/Tashkent kunlari."""
    if period == "week":
        start = today - timedelta(days=today.weekday())
        return start, start + timedelta(days=6)
    if period == "month":
        start = today.replace(day=1)
        nxt = (start + timedelta(days=32)).replace(day=1)
        return start, nxt - timedelta(days=1)
    if period == "semester":
        return min(xp_day(section.created_at), today), today
    raise ValueError(period)


def is_hidden(student_id: int) -> bool:
    return GamificationSettings.objects.filter(
        student_id=student_id, hide_from_leaderboard=True
    ).exists()


def _ranked(rows: list[Row]) -> list[Row]:
    rows.sort(key=lambda r: (-r.xp, r.name, r.student_id))
    out: list[Row] = []
    for i, row in enumerate(rows):
        rank = out[-1].rank if out and out[-1].xp == row.xp else i + 1
        out.append(Row(row.student_id, row.name, row.xp, rank))
    return out


def standings(section: Section, start: date, end: date, viewer_id: int | None) -> list[Row]:
    """Davrdagi faol, ko'rinadigan a'zolar (+ yashiringan bo'lsa ham `viewer`) — o'rinlari bilan."""
    members = Membership.objects.approved().filter(section=section).values("student_id")
    rows = (
        XpEvent.objects.filter(student_id__in=members, day__gte=start, day__lte=end)
        .values("student_id", "student__full_name")
        .annotate(
            xp=Sum("amount"),
            hidden=Coalesce(
                "student__gamification_settings__hide_from_leaderboard",
                Value(False),
                output_field=BooleanField(),
            ),
        )
        .filter(xp__gt=0)
        .order_by()
    )
    return _ranked(
        [
            Row(r["student_id"], r["student__full_name"], int(r["xp"]))
            for r in rows
            if not r["hidden"] or r["student_id"] == viewer_id
        ]
    )


def window(rows: list[Row], viewer_id: int) -> list[Row]:
    """ "Atrofingiz": o'z o'rningizdan ±`AROUND` qator (ro'yxatda bo'lmasangiz — oxirgilar)."""
    index = next((i for i, r in enumerate(rows) if r.student_id == viewer_id), len(rows))
    return rows[max(0, index - AROUND) : index + AROUND + 1]


def next_lab(student: User, section: Section, now: datetime) -> dict[str, str] | None:
    """GAM-04 "Keyingi laboratoriya": tartibdagi birinchi ochiq (oyna va ketma-ketlik) va hali
    rasmiy topshirilmagan laboratoriya mavzusi."""
    by_code = {
        w.topic.code: w
        for w in AccessWindow.objects.filter(section=section).select_related("topic")
    }
    for row in topic_progress(student, section):
        lab = row["lab"]
        if lab is None or lab["status"] == "submitted" or row["locks"]["lab"] is not None:
            continue
        if window_state(by_code.get(row["code"]), now).status == "open":
            return {"code": row["code"], "title": row["title"]}
    return None


def my_card(rows: list[Row], student_id: int) -> dict[str, Any]:
    """ "Sizning o'rningiz": o'rin, XP va keyingi (yuqoriroq) o'ringacha XP farqi."""
    mine = next((r for r in rows if r.student_id == student_id), None)
    if mine is None:
        return {"rank": None, "xp": 0, "gap_to_next": None}
    above = [r.xp for r in rows if r.xp > mine.xp]
    return {
        "rank": mine.rank,
        "xp": mine.xp,
        "gap_to_next": min(above) - mine.xp if above else None,
    }
