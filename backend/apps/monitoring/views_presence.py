"""Onlayn holat API (MON-09, MON-10; #569). Mantiq — `apps.monitoring.presence`.

- Talaba: `POST /api/me/presence {kind, topic, step, path, active}` — faqat o'z qatori (tanadagi
  ID'lar o'qilmaydi), faqat tasdiqlangan a'zo (aks holda 403); mavzu — o'z kursidan (aks holda 400).
- O'qituvchi: `GET /api/sections/{id}/presence` — o'z guruhi yoki admin (begona — 404).
- O'qituvchi: `GET /api/me/live-count` — o'z guruhlaridagi onlaynlar ("Jonli (N)" chipi).
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import STAFF_OR_INSTRUCTOR, IsStudent, authed_user
from apps.courses.models import Topic
from apps.monitoring import activity, presence
from apps.monitoring.models import STEP_MAX_LENGTH, PresenceKind
from apps.sections.access import NOT_MEMBER, visible_section_id
from apps.sections.models import Membership
from config.api import UserSettingThrottle, inline_factory


class PresenceThrottle(UserSettingThrottle):
    """Talaba bo'yicha: heartbeat (~20-30 s) va sahifa almashishi; bir nechta tab ham sig'adi."""

    scope = "presence"
    setting_name = "PRESENCE_RATE"


class PresenceIn(serializers.Serializer[dict[str, Any]]):
    kind = serializers.ChoiceField(choices=PresenceKind.choices)
    topic = serializers.RegexField(r"^[A-Za-z0-9_-]{1,32}\Z", required=False)
    step = serializers.RegexField(
        rf"^[A-Za-z0-9_-]{{1,{STEP_MAX_LENGTH}}}\Z",
        required=False,
        help_text="Ma'ruza qadami yoki lab qadami",
    )
    path = serializers.CharField(max_length=2048, required=False, trim_whitespace=False)
    active = serializers.BooleanField(
        required=False,
        default=False,
        help_text="Oxirgi 60 s da harakat bo'lgan va sahifa ko'rinib turgan (MON-11)",
    )

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if attrs["kind"] != PresenceKind.OTHER and not attrs.get("topic"):
            raise ValidationError({"topic": ["Bu faoliyat uchun mavzu kerak."]})
        if "path" in attrs:
            try:
                attrs["path"] = activity.normalize_path(attrs["path"])
            except ValueError as exc:
                raise ValidationError({"path": [str(exc)]}) from exc
        return attrs


_student = inline_factory(
    "PresenceStudent",
    {
        "id": serializers.IntegerField(),
        "hemis_id": serializers.CharField(),
        "full_name": serializers.CharField(),
    },
)
_activity = inline_factory(
    "PresenceActivity",
    {
        "kind": serializers.ChoiceField(choices=PresenceKind.choices),
        "topic": serializers.CharField(allow_null=True),
        "step": serializers.CharField(),
        "path": serializers.CharField(),
    },
)


def _entry_fields() -> dict[str, Any]:
    return {
        "student": _student(),
        "online": serializers.BooleanField(),
        "last_seen": serializers.DateTimeField(allow_null=True),
        "activity": _activity(allow_null=True),
    }


_section_entry = inline_factory("PresenceEntry", _entry_fields())
SectionPresenceOut = inline_factory(
    "SectionPresence",
    {
        "online_window_seconds": serializers.IntegerField(),
        "students": serializers.ListField(child=_section_entry()),
    },
)
_live_entry = inline_factory(
    "LivePresenceEntry",
    {
        **_entry_fields(),
        "section": inline_factory(
            "LivePresenceSection",
            {"id": serializers.IntegerField(), "name": serializers.CharField()},
        )(),
    },
)
LiveCountOut = inline_factory(
    "LiveCount",
    {"count": serializers.IntegerField(), "students": serializers.ListField(child=_live_entry())},
)


class MyPresenceView(APIView):
    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (PresenceThrottle,)

    @extend_schema(
        request=PresenceIn, responses={204: None}, summary="Onlayn holat va joriy faoliyat (MON-09)"
    )
    def post(self, request: Request) -> Response:
        student = authed_user(request)
        membership = (
            Membership.objects.approved().filter(student=student).select_related("section").first()
        )
        if membership is None:
            raise PermissionDenied(NOT_MEMBER)
        data = PresenceIn(data=request.data)
        data.is_valid(raise_exception=True)
        body = data.validated_data
        topic_id = None
        if body.get("topic"):
            topic_id = (
                Topic.objects.filter(course_id=membership.section.course_id, code=body["topic"])
                .values_list("pk", flat=True)
                .first()
            )
            if topic_id is None:
                raise ValidationError({"topic": ["Mavzu topilmadi."]})
        presence.record(
            student,
            membership.section_id,
            kind=body["kind"],
            topic_id=topic_id,
            step=body.get("step", ""),
            path=body.get("path", ""),
            active=body["active"],
        )
        activity.best_effort(activity.touch_session, request)  # RPT-03: onlayn vaqt
        return Response(status=status.HTTP_204_NO_CONTENT)


class SectionPresenceView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        responses={200: SectionPresenceOut()}, summary="Guruh: onlayn/oflayn va faoliyat (MON-09)"
    )
    def get(self, request: Request, section_id: int) -> Response:
        visible_section_id(request.user, section_id)
        return Response(
            {
                "online_window_seconds": int(presence.ONLINE_WINDOW.total_seconds()),
                "students": presence.section_presence(section_id),
            }
        )


class LiveCountView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(responses={200: LiveCountOut()}, summary="Jonli (N): o'z guruhlarim (MON-10)")
    def get(self, request: Request) -> Response:
        return Response(presence.live(authed_user(request)))
