"""AUTH-02: 5 ta xato urinish → 15 daqiqa blok. Kalit — Hemis ID + IP (egasining qarori, #11).

Saqlash: Redis (Django cache). Sabablar: TTL tabiiy; har xato urinish bazaga yozilmaydi; Redis qayta
ishga tushsa bloklar tozalanadi (qisqa muddatli — qabul qilinadi).

Poyga (race) yo'q: urinish parol tekshiruvidan **oldin** atomik `INCR` bilan band qilinadi.
Bir vaqtda
yuborilgan 20 ta so'rovdan faqat 5 tasi parolni tekshirishga yetadi; qolgani darhol bloklanadi.
Muvaffaqiyatli kirish hisoblagichni nolga qaytaradi. Blok muddati `now()` bilan solishtiriladi
(testda
soxta soat). Redis kalitlarida Hemis ID va IP ochiq emas — SHA-256 xeshi.

Qo'shimcha (API va Django Admin login'i uchun bir xil, backend ichida):
- IP bo'yicha chegara (`AUTH_LOGIN_RATE`) — ko'p Hemis ID'ni bitta paroldan sinash
  (password spraying) va Argon2 yuklamasiga qarshi; oshsa parol tekshirilmaydi.
- Hemis ID bo'yicha, IP'dan qat'i nazar (`AUTH_LOGIN_HEMIS_ID_RATE`, default 30 xato/soat) —
  ko'p IP'dan bitta akkauntni taxminlashga qarshi. Urinish oldindan band qilinadi (poyga yo'q),
  muvaffaqiyatli kirish uni qaytaradi — haqiqiy kirishlar chegarani yemaydi.
- Umumiy hisoblagich (`AUTH_LOGIN_GLOBAL_RATE`) faqat XATOLARNI sanaydi va **bloklamaydi**
  (#546): oshsa `auth.global_rate_exceeded` ogohlantirishi. Avval u parolni tekshirmasdan rad
  etardi — bir necha IP'dan yuborilgan noto'g'ri loginlar butun platformada kirishni to'xtatardi.
"""

from __future__ import annotations

import contextlib
import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

MAX_FAILURES = 5
LOCK_DURATION = timedelta(minutes=15)
_CACHE_TTL = int((LOCK_DURATION + timedelta(minutes=1)).total_seconds())
_PERIODS = {"second": 1, "minute": 60, "hour": 3600}

logger = logging.getLogger(__name__)


def now() -> datetime:
    return timezone.now()


def _key(kind: str, *parts: str) -> str:
    digest = hashlib.sha256("\0".join(parts).encode()).hexdigest()
    return f"auth:{kind}:{digest}"


def _incr(key: str, ttl: int) -> int:
    cache.add(key, 0, ttl)  # SET NX — oynani birinchi urinish ochadi
    try:
        return int(cache.incr(key))  # Redis INCRBY — atomik
    except ValueError:  # kalit shu orada muddati tugab o'chdi
        cache.add(key, 1, ttl)
        return 1


@dataclass(frozen=True)
class Attempt:
    allowed: bool
    failures_before: int  # shu urinishdan oldingi xatolar soni (audit uchun)
    reason: str = (
        ""  # rad etilganda: "lockout" (Hemis ID + IP) yoki "hemis_id" (IP'dan qat'i nazar)
    )


def is_locked(hemis_id: str, ip: str) -> bool:
    locked_until = cache.get(_key("lock", hemis_id, ip))
    return isinstance(locked_until, datetime) and now() < locked_until


def _lock(hemis_id: str, ip: str) -> None:
    cache.add(_key("lock", hemis_id, ip), now() + LOCK_DURATION, _CACHE_TTL)


def begin(hemis_id: str, ip: str) -> Attempt:
    """Parolni tekshirishdan oldin chaqiriladi. `allowed=False` — tekshirmasdan rad etish."""
    lock_key = _key("lock", hemis_id, ip)
    locked_until = cache.get(lock_key)
    if isinstance(locked_until, datetime):
        if now() < locked_until:
            return Attempt(allowed=False, failures_before=MAX_FAILURES, reason="lockout")
        cache.delete_many([lock_key, _key("fail", hemis_id, ip)])  # blok tugadi — yangi oyna
    if hemis_id_over_rate(hemis_id):
        return Attempt(allowed=False, failures_before=MAX_FAILURES, reason="hemis_id")
    count = _incr(_key("fail", hemis_id, ip), int(LOCK_DURATION.total_seconds()))
    if count > MAX_FAILURES:
        _lock(hemis_id, ip)
        return Attempt(allowed=False, failures_before=MAX_FAILURES, reason="lockout")
    limit, seconds = _parse_rate(str(settings.AUTH_LOGIN_HEMIS_ID_RATE))
    if _incr(_key("fail-id", hemis_id), seconds) > limit:  # parallel so'rovlar — atomik band qilish
        return Attempt(allowed=False, failures_before=count - 1, reason="hemis_id")
    return Attempt(allowed=True, failures_before=count - 1)


def failed(hemis_id: str, ip: str, attempt: Attempt) -> None:
    """Parol xato: band qilingan urinish xato bo'lib qoladi; 5-xatoda blok boshlanadi."""
    if attempt.failures_before + 1 >= MAX_FAILURES:
        _lock(hemis_id, ip)
    _count_global_failure()


def succeeded(hemis_id: str, ip: str) -> None:
    cache.delete_many([_key("fail", hemis_id, ip), _key("lock", hemis_id, ip)])
    # Band qilingan Hemis ID urinishi qaytariladi: haqiqiy kirishlar chegarani yemaydi.
    # ValueError — oyna shu orada tugadi, qaytaradigan narsa yo'q.
    with contextlib.suppress(ValueError):
        cache.decr(_key("fail-id", hemis_id))


def hemis_id_over_rate(hemis_id: str) -> bool:
    """IP'dan qat'i nazar shu Hemis ID bo'yicha xatolar chegarasi to'ldimi (faqat o'qiydi)."""
    limit, _ = _parse_rate(str(settings.AUTH_LOGIN_HEMIS_ID_RATE))
    return int(cache.get(_key("fail-id", hemis_id), 0)) >= limit


def global_failures() -> int:
    return int(cache.get(_key("fail-global", "all"), 0))


def _count_global_failure() -> None:
    limit, seconds = _parse_rate(str(settings.AUTH_LOGIN_GLOBAL_RATE))
    if _incr(_key("fail-global", "all"), seconds) == limit + 1:  # oynada bir marta
        logger.warning(
            "auth.global_rate_exceeded", extra={"limit": limit, "window_seconds": seconds}
        )


def _parse_rate(rate: str) -> tuple[int, int]:
    count, period = rate.split("/")
    return int(count), _PERIODS[period]


def over_ip_rate(ip: str) -> bool:
    """IP bo'yicha chegara (Hemis ID'dan qat'i nazar); har urinish sanaladi."""
    limit, seconds = _parse_rate(str(settings.AUTH_LOGIN_RATE))
    return _incr(_key("rate-ip", ip), seconds) > limit
