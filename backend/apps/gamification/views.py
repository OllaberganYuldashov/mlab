"""Mening XP'im (GAM-01, #576): `GET /api/me/xp` — jami, bugungi va kunlik chegaradan qolgani.

Faqat talaba va faqat o'zi (URL'da ID yo'q — IDOR yo'q). XP yozadigan endpoint yo'q (ADR-0013).
"""

from __future__ import annotations

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStudent
from apps.gamification import service

MyXpOut = inline_serializer(
    "MyXp",
    {
        "total": serializers.IntegerField(),
        "today": serializers.IntegerField(help_text="Bugun (Asia/Tashkent) qo'shilgan XP"),
        "daily_cap": serializers.IntegerField(),
        "remaining_today": serializers.IntegerField(),
    },
)


class MyXpView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(responses={200: MyXpOut}, summary="Mening XP'im (GAM-01)")
    def get(self, request: Request) -> Response:
        assert request.user.pk is not None  # IsStudent kafolatlaydi  # noqa: S101
        xp = service.summary(request.user.pk)
        return Response(
            {
                "total": xp.total,
                "today": xp.today,
                "daily_cap": xp.daily_cap,
                "remaining_today": xp.remaining_today,
            }
        )
