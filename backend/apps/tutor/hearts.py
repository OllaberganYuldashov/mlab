"""AI-12 (#725): "yuraklar" — sig'imi `CAPACITY`, har `HEART_EVERY` da bittadan to'ladi.

Token bucket, dangasa to'ldirish: joriy qiymat so'rov paytida hisoblanadi —
`min(CAPACITY, tokens + o'tgan vaqt / HEART_EVERY)`, fon vazifasi yo'q. Sarflash — bitta shartli
`UPDATE ... WHERE joriy >= 1`: PostgreSQL parallel UPDATE'da qator qulfini kutadi va shartni yangi
qiymat bilan qayta tekshiradi, shuning uchun ikki jarayon bitta yurakni ikki marta sarflay olmaydi
(`quota.py` bilan bir xil naqsh).

Kunlik chegaralar (AI-05) xarajat himoyasi bo'lib qoladi; yuraklar — ketma-ket savol berishdan oldin
o'ylashga undash uchun.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import ROUND_FLOOR, Decimal
from typing import Any

from django.db.models import DecimalField, ExpressionWrapper, F, Value
from django.db.models.functions import Extract, Greatest, Least
from django.utils import timezone

from apps.tutor.models import TutorBudget
from config.api import api_datetime

CAPACITY = 10
HEART_EVERY = timedelta(minutes=3)
_NUMBER: DecimalField[Any, Any] = DecimalField(max_digits=12, decimal_places=4)


@dataclass(frozen=True)
class Hearts:
    tokens: Decimal
    at: datetime

    @property
    def count(self) -> int:
        return int(self.tokens.to_integral_value(ROUND_FLOOR))

    @property
    def next_at(self) -> datetime | None:
        """Keyingi butun yurak to'ladigan vaqt; to'la bo'lsa — `None`."""
        if self.tokens >= CAPACITY:
            return None
        return self.at + float(self.count + 1 - self.tokens) * HEART_EVERY

    def payload(self) -> dict[str, Any]:
        return {
            "hearts": self.count,
            "hearts_max": CAPACITY,
            "next_heart_at": api_datetime(self.next_at),
        }


def _refilled(now: datetime) -> Least:
    """Joriy qiymat (SQL). Server soatlari farq qilsa vaqt orqaga ketmaydi — `GREATEST(0, ...)`."""
    seconds = Extract(Value(now) - F("updated_at"), "epoch", output_field=_NUMBER)
    gained = ExpressionWrapper(
        Greatest(seconds, Value(Decimal(0)), output_field=_NUMBER)
        / Value(Decimal(int(HEART_EVERY.total_seconds()))),
        output_field=_NUMBER,
    )
    return Least(
        ExpressionWrapper(F("tokens") + gained, output_field=_NUMBER),
        Value(Decimal(CAPACITY)),
        output_field=_NUMBER,
    )


def current(student_id: int, now: datetime | None = None) -> Hearts:
    """Faqat o'qish. Hali savol bermagan talabada — to'la."""
    at = now or timezone.now()
    tokens = (
        TutorBudget.objects.filter(pk=student_id)
        .annotate(refilled=_refilled(at))
        .values_list("refilled", flat=True)
        .first()
    )
    return Hearts(Decimal(CAPACITY) if tokens is None else tokens, at)


def spend(student_id: int, now: datetime | None = None) -> Hearts | None:
    """Bitta yurak; yetarli bo'lmasa — `None` (hech narsa o'zgarmaydi)."""
    at = now or timezone.now()
    TutorBudget.objects.get_or_create(
        student_id=student_id, defaults={"tokens": Decimal(CAPACITY), "updated_at": at}
    )
    rows = TutorBudget.objects.annotate(refilled=_refilled(at)).filter(
        pk=student_id, refilled__gte=1
    )
    if rows.update(tokens=_refilled(at) - Value(Decimal(1)), updated_at=at) != 1:
        return None
    return current(student_id, at)


def refund(student_id: int, now: datetime | None = None) -> None:
    """Javob olinmagan savolning yuragi qaytadi (sig'imdan oshmaydi)."""
    at = now or timezone.now()
    TutorBudget.objects.filter(pk=student_id).update(
        tokens=Least(
            _refilled(at) + Value(Decimal(1)), Value(Decimal(CAPACITY)), output_field=_NUMBER
        ),
        updated_at=at,
    )
