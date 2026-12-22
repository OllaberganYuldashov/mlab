"""Tizim darajasidagi endpoint'lar (biznes mantiqisiz)."""

from __future__ import annotations

from django.http import HttpRequest, JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from config import observability
from config.api import api_datetime


@never_cache
@require_safe
def healthz(request: HttpRequest) -> JsonResponse:
    """Liveness: jarayon tirik va so'rovga javob beradi.

    Ataylab DB va Redis'ga murojaat qilmaydi — ular uchun `/readyz`.
    Autentifikatsiyasiz: Caddy va Docker healthcheck chaqiradi; hech qanday ma'lumot qaytarmaydi.
    """
    return JsonResponse({"status": "ok"})


@never_cache
@require_safe
def readyz(request: HttpRequest) -> JsonResponse:
    """Readiness (R0-14, NFR-17): DB va Redis tayyor bo'lsa 200, aks holda 503.

    Caddy/deploy smoke testi shu bilan trafikni yo'naltiradi. Javobda faqat "ok"/"fail" —
    xato tafsiloti (host, parol, versiya) chiqmaydi, u maskalangan holda logga yoziladi.
    #575 (ADM-05): `server_time` — LAN pilotda kompyuter soati to'g'riligini tekshirish uchun
    (oynalar va test taymeri server vaqtiga tayanadi; docs/learn/lan-pilot.md).
    """
    checks = observability.readiness()
    ready = all(value == "ok" for value in checks.values())
    return JsonResponse(
        {
            "status": "ok" if ready else "unavailable",
            "checks": checks,
            "server_time": api_datetime(timezone.now()),
        },
        status=200 if ready else 503,
    )
