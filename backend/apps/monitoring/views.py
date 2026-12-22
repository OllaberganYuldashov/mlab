"""Monitoring API (MON-01, MON-02, MON-06, MON-07).

O'qituvchi (I4-03): `GET /api/sections/{id}/monitoring?topic=M01` — guruh plitkalari (snapshot);
faqat o'z guruhi yoki admin (begona — 404). Keyingi o'zgarishlar — `ws/sections/{id}/monitoring`.

Talaba faolligi (I4-02): `POST /api/labs/{code}/activity`.

Yordam navbati (I4-06, MON-04): talaba `GET/POST/DELETE /api/labs/{code}/help` (holat, so'rash,
bekor qilish — idempotent); o'qituvchi `POST /api/sections/{id}/monitoring/help/{student_id}/seen`
(`{"topic": "M01"}`) — so'rov navbatdan chiqadi. Navbat — plitkalardagi `help_requested_at` tartibi.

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

from apps.accounts.permissions import STAFF_OR_INSTRUCTOR, IsStudent
from apps.courses.models import Topic
from apps.grading.models import AssignmentStep
from apps.labs.throttles import LabSaveThrottle
from apps.monitoring import activity, realtime, service, snapshot
from apps.monitoring.models import STEP_MAX_LENGTH, LiveStatus
from apps.sections.access import approved_membership_topic, visible_section_id
from apps.sections.models import Membership, Section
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
    ok = serializers.BooleanField(
        required=False, help_text="Oxirgi ishga tushirish xatosiz — eski xato tozalanadi (#565)"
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
        student, section, topic = approved_membership_topic(request.user, code)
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
            ok=bool(data.validated_data.get("ok")),
        )
        _publish(section, topic, student.pk)
        activity.best_effort(activity.touch_session, request)  # RPT-03: onlayn vaqt
        return Response(status=status.HTTP_204_NO_CONTENT)


def _publish(section: Section, topic: Topic, student_id: int) -> dict[str, Any] | None:
    """MON-06: o'qituvchi paneliga shu talabaning yangi plitkasi (Redis yo'q bo'lsa — jim)."""
    return realtime.publish_student(section, topic, student_id)


HelpOut = inline_serializer(
    "LabHelp",
    {
        "requested_at": serializers.DateTimeField(allow_null=True),
        "seen_at": serializers.DateTimeField(allow_null=True),
    },
)


def _help_state(item: LiveStatus | None) -> dict[str, Any]:
    return {
        "requested_at": item.help_requested_at if item else None,
        "seen_at": item.help_seen_at if item else None,
    }


class LabHelpThrottle(LabActivityThrottle):
    """MON-04 (#437): `lab-activity` cheklovi faqat POST'ga — GET heartbeat chelagini yemaydi."""

    def allow_request(self, request: Request, view: APIView) -> bool:
        if request.method != "POST":
            return True
        return super().allow_request(request, view)


class LabHelpView(APIView):
    permission_classes = (IsStudent,)
    throttle_classes = (LabHelpThrottle,)

    @extend_schema(responses={200: HelpOut}, summary="Yordam so'rovi holati (MON-04)")
    def get(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        item = LiveStatus.objects.filter(student=student, section=section, topic=topic).first()
        return Response(_help_state(item))

    @extend_schema(request=None, responses={200: HelpOut}, summary="Yordam so'rash (idempotent)")
    def post(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        if submission_policy(section, topic, timezone.now()) == SubmissionStatus.CLOSED:
            return Response(
                {"code": "lab_closed", "detail": "Laboratoriya yopiq."},
                status=status.HTTP_403_FORBIDDEN,
            )
        item = service.request_help(student.pk, section.pk, topic.pk)
        _publish(section, topic, student.pk)
        return Response(_help_state(item))

    @extend_schema(responses={200: HelpOut}, summary="Yordam so'rovini bekor qilish (idempotent)")
    def delete(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        item = service.cancel_help(student.pk, section.pk, topic.pk)
        _publish(section, topic, student.pk)
        return Response(_help_state(item))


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
        "hints_used": serializers.IntegerField(
            help_text="Joriy qadamda ochilgan maslahatlar, 0..3 (LAB-13)"
        ),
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


class HelpSeenIn(serializers.Serializer[dict[str, Any]]):
    topic = serializers.CharField(max_length=32)


class HelpSeenView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)

    @extend_schema(
        request=HelpSeenIn,
        responses={200: TileOut},
        summary="Yordam so'rovi ko'rildi (MON-04): navbatdan chiqadi",
    )
    def post(self, request: Request, section_id: int, student_id: int) -> Response:
        visible_section_id(request.user, section_id)
        data = HelpSeenIn(data=request.data)
        data.is_valid(raise_exception=True)
        section = Section.objects.only("id", "course_id").get(pk=section_id)
        topic = Topic.objects.filter(
            course_id=section.course_id, code=data.validated_data["topic"]
        ).first()
        member = Membership.objects.approved().filter(section=section, student_id=student_id)
        if topic is None or not member.exists():
            raise NotFound
        service.mark_help_seen(student_id, section.pk, topic.pk)
        return Response(_publish(section, topic, student_id))


class SectionMonitorView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        parameters=[OpenApiParameter("topic", str, required=True, description="Mavzu kodi")],
        responses={200: SnapshotOut},
        summary="Jonli monitoring: guruh plitkalari",
    )
    def get(self, request: Request, section_id: int) -> Response:
        visible_section_id(request.user, section_id)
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
