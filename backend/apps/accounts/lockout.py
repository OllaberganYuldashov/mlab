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

import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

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


# #546 security-review: `cache.incr`/`decr` — EXISTS + INCRBY ikki buyruq; oraliqda kalit muddati
# tugasa, TTL'siz (abadiy) yoki manfiy hisoblagich qolardi. Lua skripti Redis'da atomik bajariladi.
_INCR_SCRIPT = """
local v = redis.call('INCR', KEYS[1])
if redis.call('TTL', KEYS[1]) < 0 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return v
"""
_REFUND_SCRIPT = """
local v = tonumber(redis.call('GET', KEYS[1]) or '0')
if v > 0 then return redis.call('DECR', KEYS[1]) end
return 0
"""


def _eval(script: str, key: str, *args: int) -> int:
    full_key = cache.make_and_validate_key(key)
    client: Any = cache._cache.get_client(full_key, write=True)  # type: ignore[attr-defined]
    return int(client.eval(script, 1, full_key, *args))


def _incr(key: str, ttl: int) -> int:
    """Atomik INCR; oynani birinchi urinish ochadi, TTL'siz kalit qolmaydi."""
    return _eval(_INCR_SCRIPT, key, ttl)


def _refund(key: str) -> None:
    """Band qilingan urinishni qaytaradi; 0 dan pastga tushmaydi, yo'q kalitni yaratmaydi."""
    _eval(_REFUND_SCRIPT, key)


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
        # Parol tekshirilmadi: Hemis ID + IP urinishi ham qaytariladi (IP lockout'ga tushmasin).
        _refund(_key("fail", hemis_id, ip))
        _refund(_key("fail-id", hemis_id))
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
    _refund(_key("fail-id", hemis_id))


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
