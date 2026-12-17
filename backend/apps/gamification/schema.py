"""OpenAPI sxemasi (GAM-01..03): XP, daraja va nishonlar bloki — `GET /api/me/xp` va talaba kartasi
(RPT-06) uchun umumiy (ARX-08: view boshqa ilovaning view modulini import qilmaydi).
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import inline_serializer
from rest_framework import serializers

from apps.gamification.rules import BadgeCode

_XP_FIELDS: dict[str, serializers.Field[Any, Any, Any, Any]] = {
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

# Bitta serializer ikki joyda: `inline_serializer` maydonlar lug'atini metaclass'da bo'shatadi,
# shuning uchun bir lug'atdan ikkinchi serializer yasalmaydi (aks holda "No response body").
XpOut = inline_serializer("MyXp", _XP_FIELDS)
