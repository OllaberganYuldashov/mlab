"""AI kunlik limitlari (AI-05; I4-14, #230): talaba va platforma bo'yicha, Asia/Tashkent kuni.

Poyga holati (isolation-anomalies): "o'qi → tekshir → yoz" emas, bitta shartli
`UPDATE ... SET used = used + 1 WHERE used < limit`. PostgreSQL READ COMMITTED'da parallel UPDATE
qator qulfini kutadi va shartni yangi qiymat bilan qayta tekshiradi — limitdan oshib ketmaydi.
Qator yo'q bo'lsa `get_or_create` (unikal cheklov poygani hal qiladi). Ikkala hisoblagich bitta
tranzaksiyada: umumiy limit tugasa talabaning +1 i ham bekor bo'ladi. Tranzaksiya qisqa —
provayder chaqiruvi uning tashqarisida (qulf AI javobini kutmaydi).

Kun (clocks-and-time): server UTC vaqti `Asia/Tashkent` ga o'giriladi — limit Toshkent yarim
tunida yangilanadi, server soat mintaqasiga bog'liq emas.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.tutor import hearts
from apps.tutor.models import TutorQuota

TASHKENT = ZoneInfo("Asia/Tashkent")
INFLIGHT_KEY_PREFIX = "ai-tutor-inflight"
_RELEASE_LOCK_LUA = (
    'if redis.call("GET", KEYS[1]) == ARGV[1] then '
    'return redis.call("DEL", KEYS[1]) '
    "else return 0 end"
)


def tashkent_day(now: datetime | None = None) -> date:
    return (now or timezone.now()).astimezone(TASHKENT).date()


@dataclass(frozen=True)
class Ticket:
    """Olingan bitta urinish: provayder javob bermasa `release` bilan qaytariladi."""

    day: date
    student_id: int
    remaining: int
    hearts: hearts.Hearts


class Exhausted(Exception):
    def __init__(self, scope: str, hearts: hearts.Hearts | None = None) -> None:
        super().__init__(scope)
        self.scope = scope  # "student" | "hearts" | "total"
        self.hearts = hearts  # faqat "hearts" uchun: keyingisi qachon to'ladi


def _take(day: date, student_id: int | None, limit: int) -> int | None:
    """+1 va qolgan son; limit tugagan bo'lsa None."""
    TutorQuota.objects.get_or_create(day=day, student_id=student_id)
    rows = TutorQuota.objects.filter(day=day, student_id=student_id, used__lt=limit)
    if rows.update(used=F("used") + 1) != 1:
        return None
    used = TutorQuota.objects.values_list("used", flat=True).get(day=day, student_id=student_id)
    return max(limit - used, 0)


def check(student_id: int, now: datetime | None = None) -> Ticket:
    """Kunlik son, yurak (AI-12) va umumiy son birga olinadi; biri tugagan bo'lsa — `Exhausted`."""
    at = now or timezone.now()
    day = tashkent_day(at)
    with transaction.atomic():
        remaining = _take(day, student_id, settings.AI_DAILY_LIMIT_PER_STUDENT)
        if remaining is None:
            raise Exhausted("student")
        left = hearts.spend(student_id, at)
        if left is None:
            raise Exhausted("hearts", hearts.current(student_id, at))
        if _take(day, None, settings.AI_DAILY_LIMIT_TOTAL) is None:
            raise Exhausted("total")  # atomic → talabaning +1 i va yuragi ham bekor
    return Ticket(day=day, student_id=student_id, remaining=remaining, hearts=left)


def add_platform_call(day: date) -> None:
    """AI-11: bir savolda ikkinchi provayder chaqiruvi — faqat platforma hisobiga (xarajat aniq).

    Limit bu yerda tekshirilmaydi: chaqiruv allaqachon bo'lgan. Talabaning soniga qo'shilmaydi.
    """
    TutorQuota.objects.filter(day=day, student_id=None).update(used=F("used") + 1)


def remaining(student_id: int, now: datetime | None = None) -> int:
    """Talabaning bugungi qolgan savollari (faqat o'qish, hisoblagichni oshirmaydi)."""
    day = tashkent_day(now)
    limit = int(settings.AI_DAILY_LIMIT_PER_STUDENT)
    used = (
        TutorQuota.objects.filter(day=day, student_id=student_id)
        .values_list("used", flat=True)
        .first()
        or 0
    )
    return max(limit - used, 0)


def release(ticket: Ticket) -> None:
    """Javob olinmagan urinishni qaytarish (bir marta chaqiriladi; 0 dan pastga tushmaydi)."""
    with transaction.atomic():
        for student_id in (ticket.student_id, None):
            TutorQuota.objects.filter(day=ticket.day, student_id=student_id, used__gt=0).update(
                used=F("used") - 1
            )
        hearts.refund(ticket.student_id, timezone.now())


def acquire_inflight(student_id: int, ttl: int) -> str | None:
    """Bitta talaba uchun parallel so'rovni cheklovchi tokenli qulfni oladi."""
    key = f"{INFLIGHT_KEY_PREFIX}:{student_id}"
    token = secrets.token_hex(16)
    if not cache.add(key, token, ttl):
        return None
    return token


def release_inflight(student_id: int, token: str) -> bool:
    """Faqat qulf egasi (bir xil token) qulfni atomik tarzda bo'shatadi."""
    key = f"{INFLIGHT_KEY_PREFIX}:{student_id}"
    backend = getattr(cache, "_cache", None)
    get_client = getattr(backend, "get_client", None)
    serializer = getattr(backend, "_serializer", None)
    if callable(get_client) and serializer is not None:
        raw_key = cache.make_and_validate_key(key)
        client = get_client(raw_key, write=True)
        raw_val = serializer.dumps(token)
        return bool(client.eval(_RELEASE_LOCK_LUA, 1, raw_key, raw_val))
    if cache.get(key) == token:
        cache.delete(key)
        return True
    return False
