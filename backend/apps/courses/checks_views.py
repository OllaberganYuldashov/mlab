"""LAB-14 (#723): `POST /api/course/topics/{code}/lecture/checks {key, chosen}`.

Faqat tasdiqlangan talaba (aks holda 403), ochiq mavzu (ACC-13); yozuv faqat so'rov egasiniki
(tanadagi ID'lar o'qilmaydi). Birinchi javob saqlanadi: takroriy so'rov 200 va o'sha javobni
qaytaradi. Savol importda o'zgargan bo'lsa (sahifa eskirgan) — 409 `question_changed`.
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStudent, authed_user
from apps.courses import checks
from apps.courses.models import LectureStep, Topic
from apps.courses.views import LectureCheckOut, _course_for
from apps.sections.access import ensure_topic_unlocked
from apps.sections.sequence import Stage
from config.api import UserSettingThrottle, inline_factory

LectureCheckErrorOut = inline_factory(
    "LectureCheckError", {"code": serializers.CharField(), "detail": serializers.CharField()}
)


class LectureCheckThrottle(UserSettingThrottle):
    """Qadam almashishi bilan bir xil stavka, alohida sanoq."""

    scope = "lecture-checks"
    setting_name = "LECTURE_PROGRESS_RATE"


class LectureCheckIn(serializers.Serializer[dict[str, Any]]):
    key = serializers.RegexField(r"^[0-9a-f]{32}\Z", help_text="Qadamdagi `check_key`")
    chosen = serializers.IntegerField(min_value=0, max_value=5, help_text="Variant indeksi, 0 dan")


class LectureCheckView(APIView):
    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (LectureCheckThrottle,)

    @extend_schema(
        request=LectureCheckIn,
        responses={200: LectureCheckOut(), 409: LectureCheckErrorOut()},
        summary="Ma'ruza savoliga yoki taxmin blokiga birinchi javob (LAB-14)",
    )
    def post(self, request: Request, code: str) -> Response:
        student = authed_user(request)
        topic = Topic.objects.filter(course=_course_for(student), code=code).first()
        if topic is None:
            raise NotFound
        steps = list(LectureStep.objects.filter(lecture__topic=topic).order_by("order"))
        if not steps:
            raise NotFound
        ensure_topic_unlocked(student, topic, Stage.TOPIC)  # ACC-13
        data = LectureCheckIn(data=request.data)
        data.is_valid(raise_exception=True)
        block = checks.find_block(steps, data.validated_data["key"])
        if block is None:
            return Response(
                {
                    "code": "question_changed",
                    "detail": "Savol yangilangan. Sahifani qayta yuklang.",
                },
                status=status.HTTP_409_CONFLICT,
            )
        chosen: int = data.validated_data["chosen"]
        if chosen >= len(block["options"]):
            raise ValidationError({"chosen": [f"0..{len(block['options']) - 1} oralig'ida."]})
        return Response(checks.result(block, checks.answer(student, topic, block, chosen)))
