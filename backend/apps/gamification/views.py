"""Mening XP'im (GAM-01, #576; GAM-02/03, #577): `GET /api/me/xp` — jami, bugungi, kunlik chegaradan
qolgani, daraja va ML unvoni, nishonlar (hammasi; olinmaganida `awarded_at` = null).

Faqat talaba va faqat o'zi (URL'da ID yo'q — IDOR yo'q). XP yozadigan endpoint yo'q (ADR-0013).
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStudent
from apps.gamification import service
from apps.gamification.rules import BadgeCode

XP_FIELDS: dict[str, serializers.Field[Any, Any, Any, Any]] = {
    "total": serializers.IntegerField(),
    "today": serializers.IntegerField(help_text="Bugun (Asia/Tashkent) qo'shilgan XP"),
    "daily_cap": serializers.IntegerField(),
    "remaining_today": serializers.IntegerField(),
    "level": serializers.IntegerField(help_text="Daraja raqami, 1 dan (GAM-02)"),
    "title": serializers.CharField(help_text="ML unvoni, masalan 'Junior ML Engineer'"),
    "level_xp": serializers.IntegerField(help_text="Joriy daraja boshlanadigan XP"),
    "next_level_xp": serializers.IntegerField(
        allow_null=True, help_text="Keyingi daraja chegarasi; oxirgi darajada null"
    ),
    "badges": inline_serializer(
        "XpBadge",
        {
            "code": serializers.ChoiceField(choices=BadgeCode.choices),
            "name": serializers.CharField(),
            "condition": serializers.CharField(),
            "awarded_at": serializers.DateTimeField(allow_null=True),
        },
        many=True,
    ),
}

MyXpOut = inline_serializer("MyXp", XP_FIELDS)


class MyXpView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(
        responses={200: MyXpOut}, summary="Mening XP'im, darajam va nishonlarim (GAM-01..3)"
    )
    def get(self, request: Request) -> Response:
        assert request.user.pk is not None  # IsStudent kafolatlaydi  # noqa: S101
        return Response(service.profile(request.user.pk).as_dict())
