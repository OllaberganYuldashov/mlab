"""Shaxsiy xabar (MON-05, I4-07): o'qituvchi plitkadan talabaga qisqa xabar yoki maslahat yuboradi.

O'qituvchi: `POST /api/sections/{id}/monitoring/messages` (`{"student", "topic", "text"}`) —
faqat o'z guruhi yoki admin (begona guruh va boshqa guruh talabasi — 404).
Talaba: `GET /api/labs/{code}/messages` — faqat o'ziga shu guruh va mavzuda yuborilganlar,
eng yangisi birinchi (oxirgi `LIST_LIMIT` ta).
Real vaqt: talabaning `user-<id>` kanaliga `monitor.message` (commit'dan keyin; Redis yo'q — sahifa
davriy so'rov bilan oladi). Matn oddiy matn: HTML talqin qilinmaydi (frontend React matni sifatida).
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.courses.models import Topic
from apps.monitoring.models import MESSAGE_MAX_LENGTH, InstructorMessage
from apps.sections.access import approved_membership_topic
from apps.sections.member_views import STAFF_OR_INSTRUCTOR, _visible_section_id
from apps.sections.models import Membership, Section
from apps.sections.realtime import user_event
from config.api import UserSettingThrottle, api_datetime

LIST_LIMIT = 20

MessageOut = inline_serializer(
    "InstructorMessage",
    {
        "id": serializers.IntegerField(),
        "text": serializers.CharField(),
        "sender": serializers.CharField(),
        "created_at": serializers.DateTimeField(),
    },
)


def _out(message: InstructorMessage, sender_name: str) -> dict[str, Any]:
    return {
        "id": message.pk,
        "text": message.text,
        "sender": sender_name,
        "created_at": api_datetime(message.created_at),
    }


class MessageIn(serializers.Serializer[dict[str, Any]]):
    student = serializers.IntegerField(min_value=1)
    topic = serializers.CharField(max_length=32)
    text = serializers.CharField(max_length=MESSAGE_MAX_LENGTH, trim_whitespace=True)


class SectionMessageThrottle(UserSettingThrottle):
    scope = "section-message"
    setting_name = "SECTION_MESSAGE_RATE"


class SectionMessageView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)
    throttle_classes = (SectionMessageThrottle,)

    @extend_schema(
        request=MessageIn,
        responses={201: MessageOut},
        summary="Talabaga shaxsiy xabar (MON-05)",
    )
    def post(self, request: Request, section_id: int) -> Response:
        _visible_section_id(request.user, section_id)
        data = MessageIn(data=request.data)
        data.is_valid(raise_exception=True)
        section = Section.objects.only("id", "course_id").get(pk=section_id)
        topic = Topic.objects.filter(
            course_id=section.course_id, code=data.validated_data["topic"]
        ).first()
        student_id: int = data.validated_data["student"]
        member = Membership.objects.approved().filter(section=section, student_id=student_id)
        if topic is None or not member.exists():
            raise NotFound
        sender = request.user
        assert isinstance(sender, User)  # STAFF_OR_INSTRUCTOR kafolatlaydi  # noqa: S101
        message = InstructorMessage.objects.create(
            section=section,
            topic=topic,
            student_id=student_id,
            sender=sender,
            text=data.validated_data["text"],
        )
        body = _out(message, sender.full_name)
        user_event(student_id, {"type": "monitor.message", "topic": topic.code, "message": body})
        return Response(body, status=status.HTTP_201_CREATED)


class LabMessagesView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(
        responses={
            200: inline_serializer(
                "LabMessages", {"messages": serializers.ListField(child=MessageOut)}
            )
        },
        summary="O'qituvchidan kelgan xabarlar (MON-05)",
    )
    def get(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        rows = (
            InstructorMessage.objects.filter(student=student, section=section, topic=topic)
            .select_related("sender")
            .only("id", "text", "created_at", "sender__full_name")
            .order_by("-created_at", "-id")[:LIST_LIMIT]
        )
        return Response({"messages": [_out(m, m.sender.full_name) for m in rows]})
