"""Monitoring API (MON-01, MON-02, MON-06, MON-07).

O'qituvchi (I4-03): `GET /api/sections/{id}/monitoring?topic=M01` — guruh plitkalari (snapshot);
faqat o'z guruhi yoki admin (begona — 404). Keyingi o'zgarishlar — `ws/sections/{id}/monitoring`.

Talaba faolligi (I4-02): `POST /api/labs/{code}/activity`.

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
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStudent
from apps.courses.models import Topic
from apps.grading.models import AssignmentStep
from apps.labs.views import LabSaveThrottle, _student_context
from apps.monitoring import realtime, service, snapshot
from apps.monitoring.models import STEP_MAX_LENGTH
from apps.sections.member_views import STAFF_OR_INSTRUCTOR, _visible_section_id
from apps.sections.models import Section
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
        # MON-06: o'qituvchi paneliga shu talabaning yangi plitkasi (Redis yo'q bo'lsa — jim).
        for tile in snapshot.tiles(section, topic, timezone.now(), student_ids=[student.pk]):
            realtime.publish_tile(section.pk, topic.code, tile)
        return Response(status=status.HTTP_204_NO_CONTENT)


TileOut = inline_serializer(
    "MonitorTile",
    {
        "student": inline_serializer(
            "MonitorStudent",
            {"id": serializers.IntegerField(), "full_name": serializers.CharField()},
        ),
        "color": serializers.ChoiceField(choices=["gray", "blue", "yellow", "red", "green"]),
        "step": serializers.CharField(),
        "step_since": serializers.DateTimeField(allow_null=True),
        "errors_on_step": serializers.IntegerField(),
        "last_error": serializers.CharField(),
        "ai_requests": serializers.IntegerField(),
        "last_seen": serializers.DateTimeField(allow_null=True),
        "help_requested_at": serializers.DateTimeField(allow_null=True),
        "level": serializers.CharField(allow_null=True),
        "variant": serializers.IntegerField(allow_null=True),
        "attempts": serializers.IntegerField(),
        "submitted": serializers.BooleanField(),
    },
)
SnapshotOut = inline_serializer(
    "MonitorSnapshot",
    {
        "topic": serializers.CharField(),
        "server_time": serializers.DateTimeField(),
        "steps": serializers.ListField(
            child=inline_serializer(
                "MonitorStep",
                {"key": serializers.CharField(), "title": serializers.CharField()},
            )
        ),
        "tiles": serializers.ListField(child=TileOut),
    },
)


class SectionMonitorView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        parameters=[OpenApiParameter("topic", str, required=True, description="Mavzu kodi")],
        responses={200: SnapshotOut},
        summary="Jonli monitoring: guruh plitkalari",
    )
    def get(self, request: Request, section_id: int) -> Response:
        _visible_section_id(request.user, section_id)
        code = request.query_params.get("topic", "")
        if not code:
            raise ValidationError({"topic": ["Mavzu kodi majburiy."]})
        section = Section.objects.only("id", "course_id").get(pk=section_id)
        topic = Topic.objects.filter(course_id=section.course_id, code=code).first()
        if topic is None:
            raise NotFound
        now = timezone.now()
        # MON-07: guruh grafigi qadamlar tartibini shu yerdan oladi (bitta so'rov).
        steps = list(
            AssignmentStep.objects.filter(
                assignment__course_id=section.course_id, assignment__topic_code=topic.code
            )
            .order_by("assignment_id", "order")
            .values("key", "title")
        )
        return Response(
            {
                "topic": topic.code,
                "server_time": now,
                "steps": steps,
                "tiles": snapshot.tiles(section, topic, now),
            }
        )
