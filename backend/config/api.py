"""API darajasidagi umumiy yordamchilar."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from django.conf import settings
from drf_spectacular.utils import inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import NotAuthenticated
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView, exception_handler

from apps.accounts.models import Role
from apps.accounts.permissions import has_role

_DATETIME = serializers.DateTimeField()


def api_datetime(value: datetime | None) -> str | None:
    """#565: qo'lda yig'iladigan javoblarda vaqt — DRF serializer'lari bilan aynan bir format.

    `TIME_ZONE` (Asia/Tashkent) bo'yicha, masalan `2026-12-12T12:30:00+05:00`; `None` — `None`.
    """
    return None if value is None else _DATETIME.to_representation(value)


class IsStaffRole(BasePermission):
    """OpenAPI sxemasi faqat super admin va admin uchun (API xaritasi hujumchiga kerak emas)."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        return has_role(request.user, Role.SUPER_ADMIN, Role.ADMIN)


class UserSettingThrottle(SimpleRateThrottle):
    """Foydalanuvchi ID bo'yicha va `settings.<setting_name>` stavkali cheklov (NFR-16)."""

    setting_name: str = ""
    methods: tuple[str, ...] | None = None

    def get_rate(self) -> str:
        return str(getattr(settings, self.setting_name))

    def allow_request(self, request: Request, view: APIView) -> bool:
        if self.methods is not None and request.method not in self.methods:
            return True
        return super().allow_request(request, view)

    def get_cache_key(self, request: Request, view: APIView) -> str | None:
        if not request.user or not request.user.is_authenticated:
            return None
        return self.cache_format % {"scope": self.scope, "ident": str(request.user.pk)}


def inline_factory(name: str, fields: dict[str, Any]) -> Callable[..., Any]:
    """#414: bitta sxema komponenti, har ishlatishga yangi obyekt.

    drf-spectacular bitta Field (yoki ichki serializer) obyekti ikki joyda e'lon qilinsa maydonni
    jim tashlab yuboradi; `inline_serializer` ni har safar chaqirish esa bir xil nomli ikki xil
    klass beradi (ogohlantirish). Shuning uchun klass bir marta yaratiladi, obyekt — har chaqiruvda
    (`many=True`, `allow_null=True` kabi argumentlar bilan).
    """
    cls = type(inline_serializer(name, fields))

    def make(**kwargs: Any) -> Any:
        return cls(**kwargs)

    return make


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """DRF xato javobi + `code` (AUTH-10, #574): `not_authenticated` — sessiya tugagan yoki
    nazorat oynasida boshqa joydan kirilgan; frontend (#595) "Sessiya tugadi" ni shundan ajratadi
    (`permission_denied` 403 bilan aralashmaydi)."""
    response = exception_handler(exc, context)
    if (
        response is not None
        and isinstance(exc, NotAuthenticated)
        and isinstance(response.data, dict)
    ):
        response.data.setdefault("code", exc.default_code)
    return response
