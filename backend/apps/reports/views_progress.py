"""Mening progressim (CNT-12, #570): `GET /api/me/progress` — har mavzu bo'yicha holat.

Faqat tasdiqlangan talaba o'z ma'lumotini ko'radi (a'zo emas yoki boshqa rol — 403). Hisob —
`apps.reports.progress`.
"""

from __future__ import annotations

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.reports import progress
from apps.sections.access import NOT_MEMBER
from apps.sections.models import Membership

MyProgressOut = inline_serializer(
    "MyProgress",
    {
        "topics": inline_serializer(
            "TopicProgress",
            {
                "code": serializers.CharField(),
                "title": serializers.CharField(),
                "order": serializers.IntegerField(),
                "lecture": inline_serializer(
                    "TopicLectureProgress",
                    {
                        "step": serializers.IntegerField(),
                        "total": serializers.IntegerField(),
                        "completed": serializers.BooleanField(),
                    },
                ),
                "quiz": inline_serializer(
                    "TopicQuizProgress",
                    {
                        "attempted": serializers.BooleanField(),
                        "best": serializers.IntegerField(
                            allow_null=True, help_text="Eng yaxshi urinish, foiz (0-100)"
                        ),
                    },
                ),
                "lab": inline_serializer(
                    "TopicLabProgress",
                    {
                        "status": serializers.ChoiceField(choices=progress.LAB_STATUSES),
                        "score": serializers.CharField(allow_null=True),
                    },
                    allow_null=True,
                ),
                "independent": inline_serializer(
                    "TopicIndependentProgress",
                    {"status": serializers.ChoiceField(choices=progress.INDEPENDENT_STATUSES)},
                    allow_null=True,
                ),
            },
            many=True,
        )
    },
)


class MyProgressView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(responses={200: MyProgressOut}, summary="Mavzular progressi (CNT-12)")
    def get(self, request: Request) -> Response:
        student = request.user
        assert isinstance(student, User)  # IsStudent kafolatlaydi  # noqa: S101
        membership = (
            Membership.objects.approved().filter(student=student).select_related("section").first()
        )
        if membership is None:
            raise PermissionDenied(NOT_MEMBER)
        return Response({"topics": progress.topic_progress(student, membership.section)})
