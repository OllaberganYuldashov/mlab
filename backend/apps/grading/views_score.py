"""100 ballik yakuniy natija API (GRD-01; I5-02, #301). Hisob — `apps.grading.final`.

Talaba: `GET /api/me/score` — o'z tasdiqlangan guruhi kursi bo'yicha (a'zo emas — 403).
O'qituvchi: `GET /api/sections/{id}/students/{student_id}/score` — faqat o'z guruhi yoki admin
(begona guruh — 404), talaba shu guruhning tasdiqlangan a'zosi bo'lishi shart (aks holda 404).
Ballar satr ("72.50"): Decimal aniqligi saqlanadi (float yo'q).
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.grading import final
from apps.sections.member_views import STAFF_OR_INSTRUCTOR, _visible_section_id
from apps.sections.models import Membership

_POINTS = serializers.DecimalField(max_digits=5, decimal_places=2)
ScoreOut = inline_serializer(
    "FinalScore",
    {
        "total": _POINTS,
        "max": serializers.IntegerField(),
        "components": serializers.ListField(
            child=inline_serializer(
                "FinalScoreComponent",
                {
                    "key": serializers.ChoiceField(choices=list(final.ORDER)),
                    "weight": serializers.IntegerField(),
                    "percent": _POINTS,
                    "points": _POINTS,
                    "available": serializers.BooleanField(),
                },
            )
        ),
    },
)


def _payload(score: final.FinalScore) -> dict[str, Any]:
    return {
        "total": f"{score.total:.2f}",
        "max": 100,
        "components": [
            {
                "key": c.key,
                "weight": c.weight,
                "percent": f"{c.percent:.2f}",
                "points": f"{c.points:.2f}",
                "available": c.available,
            }
            for c in score.components
        ],
    }


class MyScoreView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(responses={200: ScoreOut}, summary="Mening yakuniy (tavsiya) ballim")
    def get(self, request: Request) -> Response:
        student = request.user
        assert isinstance(student, User)  # IsStudent kafolatlaydi  # noqa: S101
        membership = (
            Membership.objects.approved()
            .filter(student=student)
            .select_related("section__course")
            .first()
        )
        if membership is None:
            raise PermissionDenied("Siz hali tasdiqlangan guruh a'zosi emassiz.")
        return Response(_payload(final.compute(student, membership.section.course)))


class StudentScoreView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(responses={200: ScoreOut}, summary="Talabaning yakuniy (tavsiya) bali")
    def get(self, request: Request, section_id: int, student_id: int) -> Response:
        _visible_section_id(request.user, section_id)
        membership = (
            Membership.objects.approved()
            .filter(section_id=section_id, student_id=student_id)
            .select_related("section__course", "student")
            .first()
        )
        if membership is None:
            raise NotFound
        return Response(_payload(final.compute(membership.student, membership.section.course)))
