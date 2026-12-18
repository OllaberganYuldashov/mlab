"""Email ogohlantirish (NFR-17, ADM-03; #551, ARX-03): 5xx, navbat, sandbox va disk.

- `ServerErrorCounterMiddleware` har 5xx javobni Redis'dagi daqiqalik kalitga qo'shadi
  (10 daqiqa yashaydi).
- Celery beat har daqiqada `check_and_notify()` ni chaqiradi: so'nggi 5 daqiqadagi 5xx, navbat
  (soni va eng eskisining kutishi), sandbox launcher `/healthz` va disk bo'sh joyi — tekshiruvlar
  `system_status` bilan bir xil.
- Chegaradan oshgan har tur uchun ogohlantirish `ALERT_REPEAT_MINUTES` (30) ichida bir marta;
  bir daqiqada bir nechta muammo bo'lsa — bitta email. Yuborib bo'lmasa — "yuborildi" deb
  belgilanmaydi (keyingi daqiqada qayta urinadi).

Maxfiylik (NFR-11): email'da faqat raqam va holat — launcher URL, Redis/DB manzili, xato matni,
talaba ma'lumoti yo'q. `ALERT_EMAIL_TO` bo'sh bo'lsa (dev) — hech narsa tekshirilmaydi.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from asgiref.sync import iscoroutinefunction, markcoroutinefunction, sync_to_async
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.http import HttpRequest, HttpResponse
from django.utils import timezone

from apps.monitoring import system_status

logger = logging.getLogger("mlab.alerts")

WINDOW_MINUTES = 5
COUNTER_TTL = 10 * 60  # s: oynadan uzunroq, Redis o'zi tozalaydi
_COUNTER_KEY = "mlab:alerts:5xx:{minute}"
_SENT_KEY = "mlab:alerts:sent:{kind}"


def _minute(at: datetime) -> int:
    return int(at.timestamp()) // 60


def record_server_error(at: datetime | None = None) -> None:
    """5xx ni joriy daqiqa kalitiga qo'shadi. Xato ko'tarmaydi: hisoblagich javobni buzmasin."""
    key = _COUNTER_KEY.format(minute=_minute(at or timezone.now()))
    try:
        cache.add(key, 0, timeout=COUNTER_TTL)
        cache.incr(key)
    except Exception as exc:  # Redis ishlamasa ham foydalanuvchi o'z javobini oladi
        logger.warning(
            "alerts.counter_failed",
            extra={"event": "alerts.counter_failed", "error": type(exc).__name__},
        )


def recent_server_errors(at: datetime) -> int:
    """So'nggi `WINDOW_MINUTES` daqiqadagi (joriy daqiqa bilan) 5xx soni."""
    now = _minute(at)
    keys = [_COUNTER_KEY.format(minute=now - offset) for offset in range(WINDOW_MINUTES)]
    return sum(int(value) for value in cache.get_many(keys).values())


class ServerErrorCounterMiddleware:
    """`RequestIdMiddleware` dan keyin: ichkaridagi istisnolar ham bu yerga 500 bo'lib keladi.

    Sync va async (#475 kabi): ASGI'da faqat-sinxron middleware zanjirni bitta thread'ga tiqadi.
    """

    sync_capable = True
    async_capable = True

    def __init__(self, get_response: Callable[[HttpRequest], Any]) -> None:
        self.get_response = get_response
        self._is_async = iscoroutinefunction(get_response)
        if self._is_async:
            markcoroutinefunction(self)

    def __call__(self, request: HttpRequest) -> Any:
        if self._is_async:
            return self.__acall__(request)
        response = self.get_response(request)
        if response.status_code >= 500:
            record_server_error()
        return response

    async def __acall__(self, request: HttpRequest) -> HttpResponse:
        response: HttpResponse = await self.get_response(request)
        if response.status_code >= 500:  # kamdan-kam: thread'ga o'tish narxi faqat xatoda
            await sync_to_async(record_server_error)()
        return response


@dataclass(frozen=True)
class Alert:
    kind: str
    text: str


def _check_5xx(at: datetime) -> Alert | None:
    count = recent_server_errors(at)
    if count < int(settings.ALERT_5XX_THRESHOLD):
        return None
    return Alert("5xx", f"So'nggi {WINDOW_MINUTES} daqiqada {count} ta 5xx (server) xato.")


def _check_queue(at: datetime) -> Alert | None:
    queue = system_status.queue_status(at)
    oldest = queue["oldest_queued_seconds"]
    too_deep = queue["queued"] >= int(settings.ALERT_QUEUE_DEPTH)
    too_slow = oldest is not None and oldest >= int(settings.ALERT_QUEUE_WAIT_SECONDS)
    if queue["status"] == "fail" and oldest is None and not queue["queued"]:
        # Navbatni o'qib bo'lmadi (DB xatosi) — bu ham ogohlantirish.
        return Alert("queue", "Baholash navbatini o'qib bo'lmadi (baza xatosi, loglarni ko'ring).")
    if not (too_deep or too_slow):
        return None
    wait = f"{oldest // 60} daqiqa" if oldest is not None else "—"
    return Alert(
        "queue",
        f"Baholash navbati: {queue['queued']} ta kutmoqda, {queue['running']} ta tekshirilmoqda, "
        f"eng eskisi {wait} kutmoqda (worker ishlayaptimi?).",
    )


def _check_sandbox(at: datetime) -> Alert | None:
    if system_status.sandbox_status()["status"] == "ok":
        return None
    return Alert("sandbox", "Sandbox launcher javob bermayapti (/healthz) — baholash to'xtagan.")


def _check_disk(at: datetime) -> Alert | None:
    disk = system_status.disk_status()
    if disk["free_percent"] >= int(settings.ALERT_DISK_FREE_PERCENT):
        return None
    free_gb = disk["free_bytes"] / 2**30
    return Alert("disk", f"Disk: {disk['free_percent']}% bo'sh ({free_gb:.1f} GB qoldi).")


CHECKS: tuple[Callable[[datetime], Alert | None], ...] = (
    _check_5xx,
    _check_queue,
    _check_sandbox,
    _check_disk,
)


def evaluate(at: datetime) -> list[Alert]:
    """Barcha tekshiruvlar; biri yiqilsa qolganlari baribir ishlaydi (xato turi faqat logga)."""
    found: list[Alert] = []
    for check in CHECKS:
        try:
            alert = check(at)
        except Exception as exc:
            logger.warning(
                "alerts.check_failed",
                extra={
                    "event": "alerts.check_failed",
                    "check": check.__name__,
                    "error": type(exc).__name__,
                },
            )
            continue
        if alert is not None:
            found.append(alert)
    return found


def _claim(kind: str, at: datetime) -> bool:
    """Shu tur uchun `ALERT_REPEAT_MINUTES` ichida birinchi ogohlantirishmi (Redis kaliti)."""
    repeat = timedelta(minutes=int(settings.ALERT_REPEAT_MINUTES))
    key = _SENT_KEY.format(kind=kind)
    stamp = int(at.timestamp())
    ttl = int(repeat.total_seconds())
    if cache.add(key, stamp, timeout=ttl):
        return True
    last = cache.get(key)
    if last is not None and stamp - int(last) < ttl:
        return False
    cache.set(key, stamp, timeout=ttl)
    return True


def _release(kind: str) -> None:
    cache.delete(_SENT_KEY.format(kind=kind))


def check_and_notify(at: datetime | None = None) -> list[str]:
    """Beat har daqiqada chaqiradi. Qaytaradi: email bilan yuborilgan turlar."""
    recipients = list(settings.ALERT_EMAIL_TO)
    if not recipients:
        return []
    now = at or timezone.now()
    fresh = [alert for alert in evaluate(now) if _claim(alert.kind, now)]
    if not fresh:
        return []
    kinds = [alert.kind for alert in fresh]
    subject = "[MLab] Ogohlantirish: " + ", ".join(kinds)
    local = timezone.localtime(now).strftime("%Y-%m-%d %H:%M")
    lines = [f"MLab serveri ({local}, Toshkent vaqti):", ""]
    lines += [f"- {alert.text}" for alert in fresh]
    lines += [
        "",
        "Batafsil: super admin -> Tizim holati sahifasi. Server loglari: docs/learn/alerting.md.",
        f"Shu tur bo'yicha keyingi email — muammo davom etsa, "
        f"{settings.ALERT_REPEAT_MINUTES} daqiqadan keyin.",
    ]
    try:
        send_mail(subject, "\n".join(lines), None, recipients, fail_silently=False)
    except Exception as exc:  # SMTP ishlamasa — keyingi daqiqada qayta urinamiz
        for kind in kinds:
            _release(kind)
        logger.error(
            "alerts.send_failed",
            extra={"event": "alerts.send_failed", "kinds": kinds, "error": type(exc).__name__},
        )
        return []
    logger.warning("alerts.sent", extra={"event": "alerts.sent", "kinds": kinds})
    return kinds
