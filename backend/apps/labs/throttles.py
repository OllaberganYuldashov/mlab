"""Laboratoriya API throttle'lari (LAB-05, INT-01): talaba bo'yicha, IP emas (sinf — bitta NAT).

`labs` va `monitoring` view'lari ishlatadi — view → view importi bo'lmasin (ARX-08, #556).
"""

from __future__ import annotations

from django.conf import settings
from rest_framework.request import Request
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView


class LabSaveThrottle(SimpleRateThrottle):
    """Avtosaqlash — talaba bo'yicha (bir sinf bitta NAT ortida bo'lgani uchun IP emas)."""

    scope = "lab-save"

    def get_rate(self) -> str:
        return str(settings.LAB_SAVE_RATE)

    def allow_request(self, request: Request, view: APIView) -> bool:
        return request.method != "PUT" or super().allow_request(request, view)

    def get_cache_key(self, request: Request, view: APIView) -> str:
        return self.cache_format % {"scope": self.scope, "ident": str(request.user.pk)}


class LabEventThrottle(LabSaveThrottle):
    scope = "lab-event"

    def get_rate(self) -> str:
        return str(settings.LAB_EVENT_RATE)

    def allow_request(self, request: Request, view: APIView) -> bool:
        return SimpleRateThrottle.allow_request(self, request, view)
