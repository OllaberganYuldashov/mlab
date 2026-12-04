"""Tizim holati API (ADM-03; I5-16, #315): `GET /api/admin/system-status` — faqat super admin.

Hisob — `system_status.collect`. Kesh yo'q: sahifa "Yangilash" bosilganda yangi o'lchov oladi;
so'rov bir necha soniyada qaytadi (launcher tekshiruvi 3 s bilan cheklangan).
"""

from __future__ import annotations

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsSuperAdmin
from apps.monitoring import system_status

_STATUS = serializers.ChoiceField(choices=["ok", "warn", "fail"])
_CHECK = serializers.ChoiceField(choices=["ok", "fail"])

SystemStatusOut = inline_serializer(
    "SystemStatus",
    {
        "checked_at": serializers.DateTimeField(),
        "services": inline_serializer("SystemServices", {"db": _CHECK, "redis": _CHECK}),
        "queue": inline_serializer(
            "SystemQueue",
            {
                "status": _STATUS,
                "queued": serializers.IntegerField(),
                "running": serializers.IntegerField(),
                "oldest_queued_seconds": serializers.IntegerField(allow_null=True),
            },
        ),
        "sandbox": inline_serializer(
            "SystemSandbox",
            {"status": _CHECK, "backend": serializers.ChoiceField(choices=["launcher", "fake"])},
        ),
        "ai": inline_serializer(
            "SystemAi",
            {
                "status": _STATUS,
                "provider": serializers.ChoiceField(choices=["fake", "gemini"]),
                "used_today": serializers.IntegerField(),
                "limit_today": serializers.IntegerField(),
                "student_limit": serializers.IntegerField(),
                "students_at_limit": serializers.IntegerField(),
            },
        ),
        "disk": inline_serializer(
            "SystemDisk",
            {
                "status": _STATUS,
                "total_bytes": serializers.IntegerField(),
                "free_bytes": serializers.IntegerField(),
                "free_percent": serializers.IntegerField(),
            },
        ),
    },
)


class SystemStatusView(APIView):
    permission_classes = (IsSuperAdmin,)

    @extend_schema(responses={200: SystemStatusOut}, summary="Tizim holati (super admin)")
    def get(self, request: Request) -> Response:
        return Response(system_status.collect())
