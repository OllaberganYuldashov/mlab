"""RPT-03 (#312): faollik hodisalari API.

- `POST /api/me/activity` — brauzer sahifa ko'rishini yozadi (va sessiyani faol saqlaydi).
- `GET /api/me/activity` — talabaning o'z faolligi (RPT-05 "Mening ma'lumotlarim" asosi).
- `GET /api/sections/{id}/students/{student_id}/activity` — guruh o'qituvchisi va admin (IDOR: 404).
Ro'yxatlar oxirgi yozuvlar bilan chegaralangan (to'liq eksport — RPT-01/RPT-05).
"""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR
from apps.labs.models import LabEvent, LabEventKind
from apps.monitoring import activity
from apps.monitoring.models import ActivityEvent, ActivityKind, UserSession
from apps.sections.access import visible_section_id
from apps.sections.models import Membership
from config.api import UserSettingThrottle, api_datetime

SESSIONS_LIMIT = 50
EVENTS_LIMIT = 100
PASTES_LIMIT = 100
PASTE_KINDS = (LabEventKind.PASTE, LabEventKind.PASTE_BLOCKED)


class ActivityEventThrottle(UserSettingThrottle):
    scope = "activity-event"
    setting_name = "ACTIVITY_EVENT_RATE"
    methods = ("POST",)


class PageViewIn(serializers.Serializer[dict[str, Any]]):
    path = serializers.CharField(max_length=2048, trim_whitespace=False)


ActivityOut = inline_serializer(
    "ActivityReport",
    {
        "sessions": inline_serializer(
            "ActivitySession",
            {
                "id": serializers.IntegerField(),
                "started_at": serializers.DateTimeField(),
                "last_seen_at": serializers.DateTimeField(),
                "ended_at": serializers.DateTimeField(allow_null=True),
                "online_seconds": serializers.IntegerField(),
                "ip": serializers.CharField(allow_null=True),
                "device": serializers.CharField(),
                "browser": serializers.CharField(),
                "os": serializers.CharField(),
            },
            many=True,
        ),
        "events": inline_serializer(
            "ActivityEventItem",
            {
                "kind": serializers.ChoiceField(choices=ActivityKind.values),
                "path": serializers.CharField(),
                "session_id": serializers.IntegerField(allow_null=True),
                "at": serializers.DateTimeField(),
            },
            many=True,
        ),
        "pastes": inline_serializer(
            "ActivityPaste",
            {
                "topic": serializers.CharField(),
                "kind": serializers.CharField(),
                "size": serializers.IntegerField(),
                "at": serializers.DateTimeField(),
            },
            many=True,
        ),
    },
)


def _report(user_id: int, pastes: QuerySet[LabEvent]) -> dict[str, Any]:
    sessions = UserSession.objects.filter(user_id=user_id).order_by("-started_at", "-id")
    events = ActivityEvent.objects.filter(user_id=user_id).order_by("-at", "-id")
    return {
        "sessions": [
            {
                "id": s.pk,
                "started_at": api_datetime(s.started_at),
                "last_seen_at": api_datetime(s.last_seen_at),
                "ended_at": api_datetime(s.ended_at),
                "online_seconds": int((s.last_seen_at - s.started_at).total_seconds()),
                "ip": s.ip,
                "device": s.device,
                "browser": s.browser,
                "os": s.os,
            }
            for s in sessions[:SESSIONS_LIMIT]
        ],
        "events": [
            {"kind": e.kind, "path": e.path, "session_id": e.session_id, "at": api_datetime(e.at)}
            for e in events[:EVENTS_LIMIT]
        ],
        "pastes": [
            {"topic": p.topic.code, "kind": p.kind, "size": p.size, "at": api_datetime(p.at)}
            for p in pastes.select_related("topic").order_by("-at", "-id")[:PASTES_LIMIT]
        ],
    }


class MyActivityView(APIView):
    permission_classes = (IsAuthenticated,)
    parser_classes = (JSONParser,)
    throttle_classes = (ActivityEventThrottle,)

    @extend_schema(responses={200: ActivityOut}, summary="Mening faolligim (RPT-03)")
    def get(self, request: Request) -> Response:
        user = request.user
        assert isinstance(user, User)  # IsAuthenticated kafolatlaydi  # noqa: S101
        return Response(
            _report(user.pk, LabEvent.objects.filter(student=user, kind__in=PASTE_KINDS))
        )

    @extend_schema(request=PageViewIn, responses={204: None}, summary="Sahifa ko'rildi (RPT-03)")
    def post(self, request: Request) -> Response:
        user = request.user
        assert isinstance(user, User)  # IsAuthenticated kafolatlaydi  # noqa: S101
        data = PageViewIn(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            path = activity.normalize_path(data.validated_data["path"])
        except ValueError as exc:
            raise ValidationError({"path": [str(exc)]}) from exc
        activity.record_page_view(request, user, path)
        return Response(status=status.HTTP_204_NO_CONTENT)


class StudentActivityView(APIView):
    """Guruh o'qituvchisi (o'z guruhi) va admin; talaba guruhning tasdiqlangan a'zosi."""

    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(responses={200: ActivityOut}, summary="Talaba faolligi (RPT-03)")
    def get(self, request: Request, section_id: int, student_id: int) -> Response:
        visible_section_id(request.user, section_id)
        if (
            not Membership.objects.approved()
            .filter(section_id=section_id, student_id=student_id)
            .exists()
        ):
            raise NotFound
        # Sessiya/IP/qurilma — akkaunt bo'yicha (RPT-04: faol qurilma, IP ro'yxati);
        # paste — faqat shu guruh.
        pastes = LabEvent.objects.filter(
            student_id=student_id, section_id=section_id, kind__in=PASTE_KINDS
        )
        return Response(_report(student_id, pastes))
