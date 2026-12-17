"""Mening XP'im (GAM-01, #576; GAM-02/03, #577): `GET /api/me/xp` — jami, bugungi, kunlik chegaradan
qolgani, daraja va ML unvoni, nishonlar (hammasi; olinmaganida `awarded_at` = null).

Faqat talaba va faqat o'zi (URL'da ID yo'q — IDOR yo'q). XP yozadigan endpoint yo'q (ADR-0013).

Guruh reytingi (GAM-04..07, #578): `GET /api/sections/{id}/leaderboard?period=&around=me` va
`GET/PATCH /api/me/gamification` (reytingdan yashirinish). Qoidalar — `leaderboard.py`.
"""

from __future__ import annotations

from typing import Any

from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.accounts.permissions import IsAdmin, IsInstructor, IsStudent, IsSuperAdmin, has_role
from apps.gamification import leaderboard, service
from apps.gamification.models import GamificationSettings
from apps.gamification.schema import XpOut
from apps.sections.access import visible_section
from apps.sections.models import MembershipStatus, Section

APPROVED = MembershipStatus.APPROVED
AROUND_STUDENT_ONLY = "'around=me' faqat talaba uchun."


class MyXpView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(
        responses={200: XpOut}, summary="Mening XP'im, darajam va nishonlarim (GAM-01..03)"
    )
    def get(self, request: Request) -> Response:
        assert request.user.pk is not None  # IsStudent kafolatlaydi  # noqa: S101
        return Response(service.profile(request.user.pk).as_dict())


# --- Guruh reytingi (GAM-04..07, #578) -----------------------------------------------------------


def _rows(name: str) -> Any:
    """Har joy uchun yangi serializer (NFR-08: bitta Field obyekti ikki joyda bo'lmasin)."""
    return inline_serializer(
        name,
        {
            "rank": serializers.IntegerField(help_text="Teng XP — bir xil o'rin (1, 2, 2, 4)"),
            "name": serializers.CharField(help_text="Ko'rinadigan ism (FIO)"),
            "xp": serializers.IntegerField(),
            "is_me": serializers.BooleanField(),
        },
        many=True,
    )


LeaderboardOut = inline_serializer(
    "Leaderboard",
    {
        "period": serializers.ChoiceField(choices=leaderboard.PERIODS),
        "starts_on": serializers.DateField(),
        "ends_on": serializers.DateField(),
        "count": serializers.IntegerField(help_text="Reytingdagi faol ishtirokchilar soni"),
        "top": _rows("LeaderboardTop"),
        "rows": _rows("LeaderboardRow"),
        "me": inline_serializer(
            "LeaderboardMe",
            {
                "rank": serializers.IntegerField(allow_null=True),
                "xp": serializers.IntegerField(),
                "gap_to_next": serializers.IntegerField(
                    allow_null=True, help_text="Keyingi (yuqoriroq) o'ringacha XP"
                ),
                "hidden": serializers.BooleanField(),
                "next_lab": inline_serializer(
                    "LeaderboardNextLab",
                    {"code": serializers.CharField(), "title": serializers.CharField()},
                    allow_null=True,
                ),
            },
            allow_null=True,
            help_text="Faqat talaba uchun; o'qituvchi va admin — null",
        ),
    },
)


class _LeaderboardQuery(serializers.Serializer[dict[str, Any]]):
    period = serializers.ChoiceField(choices=leaderboard.PERIODS, default="week")
    around = serializers.ChoiceField(choices=["me"], required=False)


def _leaderboard_section(user: Any, section_id: int) -> Section:
    """Talaba — faqat o'z (tasdiqlangan) guruhi; o'qituvchi — o'z guruhlari; admin — hammasi.
    Aks holda 404 (IDOR: begona guruh borligi oshkor bo'lmaydi)."""
    if has_role(user, Role.STUDENT):
        section = (
            Section.objects.filter(
                pk=section_id, memberships__student=user, memberships__status=APPROVED
            )
            .select_related("course")
            .first()
        )
        if section is None:
            raise NotFound
        return section
    return visible_section(user, section_id)


class LeaderboardView(APIView):
    permission_classes = (IsStudent | IsInstructor | IsAdmin | IsSuperAdmin,)

    @extend_schema(
        parameters=[_LeaderboardQuery],
        responses={200: LeaderboardOut},
        summary="Guruh reytingi (GAM-04..07)",
    )
    def get(self, request: Request, section_id: int) -> Response:
        section = _leaderboard_section(request.user, section_id)
        query = _LeaderboardQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        user = request.user
        viewer = user if isinstance(user, User) and has_role(user, Role.STUDENT) else None
        around = query.validated_data.get("around")
        if around and viewer is None:
            raise ValidationError({"around": [AROUND_STUDENT_ONLY]})
        now = timezone.now()
        period = query.validated_data["period"]
        start, end = leaderboard.period_bounds(period, section, service.xp_day(now))
        viewer_id = viewer.pk if viewer is not None else None
        rows = leaderboard.standings(section, start, end, viewer_id)
        me, shown = None, rows
        if viewer is not None:
            me = {
                **leaderboard.my_card(rows, viewer.pk),
                "hidden": leaderboard.is_hidden(viewer.pk),
                "next_lab": leaderboard.next_lab(viewer, section, now),
            }
            if around:
                shown = leaderboard.window(rows, viewer.pk)
        return Response(
            {
                "period": period,
                "starts_on": start,
                "ends_on": end,
                "count": len(rows),
                "top": [r.as_dict(viewer_id) for r in rows[: leaderboard.TOP]],
                "rows": [r.as_dict(viewer_id) for r in shown],
                "me": me,
            }
        )


class MyGamificationSerializer(serializers.ModelSerializer[GamificationSettings]):
    class Meta:
        model = GamificationSettings
        fields = ("hide_from_leaderboard",)


class MyGamificationView(APIView):
    """GAM-07: `GET/PATCH /api/me/gamification` — faqat talaba va faqat o'zi (URL'da ID yo'q)."""

    permission_classes = (IsStudent,)

    def _settings(self, request: Request) -> GamificationSettings:
        """Mavjud sozlama yoki saqlanmagan standart (GET qator yaratmaydi)."""
        user = request.user
        assert isinstance(user, User)  # IsStudent kafolatlaydi  # noqa: S101
        return GamificationSettings.objects.filter(student=user).first() or (
            GamificationSettings(student=user)
        )

    @extend_schema(responses={200: MyGamificationSerializer}, summary="Reyting maxfiyligi (GAM-07)")
    def get(self, request: Request) -> Response:
        return Response(MyGamificationSerializer(self._settings(request)).data)

    @extend_schema(
        request=MyGamificationSerializer,
        responses={200: MyGamificationSerializer},
        summary="Reytingdan yashirinish (GAM-07)",
    )
    def patch(self, request: Request) -> Response:
        serializer = MyGamificationSerializer(
            self._settings(request), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
