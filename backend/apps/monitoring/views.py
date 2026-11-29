"""Talaba faolligi API (I4-02; MON-02, MON-06): `POST /api/labs/{code}/activity`.

Brauzer heartbeat (har 15 s), qadam o'zgarishi va ishga tushirish xatosini yuboradi. Yozuv faqat
so'rov egasiniki (tanadagi ID'lar o'qilmaydi — IDOR yo'q), vaqt — server soati.
Faqat matn va holat keladi: talaba kodi serverda bajarilmaydi (AGR-03). Qadam topshiriqdagi
kalitlardan biri bo'lishi shart. Laboratoriya yopiq bo'lsa — 403 `lab_closed` (monitoring faqat
ochiq oynada). Javob 204: mijoz natijani kutmaydi, xato bo'lsa jim o'tkazib yuboradi.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStudent
from apps.grading.models import AssignmentStep
from apps.labs.views import LabSaveThrottle, _student_context
from apps.monitoring import service
from apps.monitoring.models import STEP_MAX_LENGTH
from apps.sections.policy import SubmissionStatus, submission_policy

# Kiruvchi xato matni chegarasi (saqlashda ERROR_MAX_LENGTH gacha qisqartiriladi).
ERROR_INPUT_MAX = 2000


class LabActivityThrottle(LabSaveThrottle):
    """Talaba bo'yicha: heartbeat 4/min + qadam va xatolar; bir nechta tab ham sig'adi."""

    scope = "lab-activity"

    def get_rate(self) -> str:
        return str(settings.LAB_ACTIVITY_RATE)

    def allow_request(self, request: Request, view: APIView) -> bool:
        return super(LabSaveThrottle, self).allow_request(request, view)


class ActivityIn(serializers.Serializer[dict[str, Any]]):
    step = serializers.RegexField(rf"^[A-Za-z0-9_-]{{1,{STEP_MAX_LENGTH}}}\Z", required=False)
    error = serializers.CharField(
        max_length=ERROR_INPUT_MAX, required=False, allow_blank=True, trim_whitespace=True
    )


class LabActivityView(APIView):
    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (LabActivityThrottle,)

    @extend_schema(
        request=ActivityIn,
        responses={204: None},
        summary="Laboratoriyadagi faollik: heartbeat, qadam, xato",
    )
    def post(self, request: Request, code: str) -> Response:
        student, section, topic = _student_context(request.user, code)
        data = ActivityIn(data=request.data)
        data.is_valid(raise_exception=True)
        step: str | None = data.validated_data.get("step")
        if (
            step
            and not AssignmentStep.objects.filter(
                assignment__course_id=section.course_id,
                assignment__topic_code=topic.code,
                key=step,
            ).exists()
        ):
            raise ValidationError({"step": ["Topshiriqda bunday qadam yo'q."]})
        if submission_policy(section, topic, timezone.now()) == SubmissionStatus.CLOSED:
            return Response(
                {"code": "lab_closed", "detail": "Laboratoriya yopiq."},
                status=status.HTTP_403_FORBIDDEN,
            )
        service.record(
            student.pk,
            section.pk,
            topic.pk,
            step=step,
            error=data.validated_data.get("error") or None,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
