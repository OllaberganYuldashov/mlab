"""Laboratoriya izohlari kanali API (COM-05; #674 da `views.py` dan ajratildi)."""

from __future__ import annotations

from django.db import transaction
from django.db.models import Exists, QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR, IsStudent
from apps.audit import record
from apps.audit.models import Action
from apps.chat import realtime
from apps.chat.models import (
    ChatMessage,
    LabCommentChannel,
    MessageScope,
)
from apps.chat.serializers import (
    BEFORE,
    ChatMessageIn,
    LabCommentsOut,
    LabCommentsStateIn,
    LabCommentsStateOut,
    MessageOut,
)
from apps.chat.service import (
    PAGE_SIZE,
    _before_filter,
    _lab_channel_open,
    _own_section,
    _post,
    _soft_delete,
    _student_lab_topic,
    _topic_for_section,
    message_out,
)
from apps.chat.threads import hidden_by
from apps.chat.throttles import (
    ChatThrottle,
    StaffChatWriteThrottle,
)
from apps.courses.models import Topic
from apps.sections.access import visible_section_id
from apps.sections.models import Section


def _lab_history(section: Section, topic: Topic, request: Request) -> Response:
    viewer = request.user
    assert isinstance(viewer, User)  # ruxsat klassi kafolatlaydi  # noqa: S101
    rows: QuerySet[ChatMessage] = _before_filter(
        ChatMessage.objects.filter(section=section, scope=MessageScope.LAB, topic=topic)
        .exclude(Exists(hidden_by(viewer)))  # COM-08
        .select_related("author", "author__profile_photo", "topic")
        .only(
            "id",
            "text",
            "scope",
            "has_image",
            "topic_id",
            "created_at",
            "deleted_at",
            "author__id",
            "author__full_name",
            "author__role",
            "author__profile_photo__token",
            "topic__code",
        )
        .order_by("-id"),
        request,
    )
    page = list(rows[: PAGE_SIZE + 1])
    more = len(page) > PAGE_SIZE
    page = page[:PAGE_SIZE]
    return Response(
        {
            "messages": [message_out(m, recipients_override=[]) for m in page],
            "next_before": page[-1].pk if more else None,
            "is_open": _lab_channel_open(section, topic),
        }
    )


class MyLabCommentsView(APIView):
    """COM-04: laboratoriya izohlari kanali (talaba)."""

    permission_classes = (IsStudent,)
    parser_classes = (JSONParser, MultiPartParser, FormParser)
    throttle_classes = (ChatThrottle,)

    @extend_schema(
        parameters=[BEFORE],
        responses={200: LabCommentsOut},
        summary="Laboratoriya izohlari tarixi",
    )
    def get(self, request: Request, code: str) -> Response:
        section = _own_section(request.user)
        return _lab_history(section, _student_lab_topic(request, section, code), request)

    @extend_schema(
        request=ChatMessageIn,
        responses={201: MessageOut},
        summary="Laboratoriya izohiga yozish",
    )
    def post(self, request: Request, code: str) -> Response:
        section = _own_section(request.user)
        topic = _student_lab_topic(request, section, code)
        return _post(section, request, student=True, topic=topic)


class SectionLabCommentsView(APIView):
    """COM-04: laboratoriya izohlari kanali (o'qituvchi/admin)."""

    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser, MultiPartParser, FormParser)
    throttle_classes = (StaffChatWriteThrottle,)

    @extend_schema(
        parameters=[BEFORE],
        responses={200: LabCommentsOut},
        summary="Laboratoriya izohlari (o'qituvchi)",
    )
    def get(self, request: Request, section_id: int, code: str) -> Response:
        visible_section_id(request.user, section_id)
        section = Section.objects.select_related("course").get(pk=section_id)
        return _lab_history(section, _topic_for_section(section, code), request)

    @extend_schema(
        request=ChatMessageIn,
        responses={201: MessageOut},
        summary="Laboratoriya izohiga yozish (o'qituvchi)",
    )
    def post(self, request: Request, section_id: int, code: str) -> Response:
        visible_section_id(request.user, section_id)
        section = Section.objects.select_related("course").get(pk=section_id)
        return _post(section, request, student=False, topic=_topic_for_section(section, code))


class SectionLabCommentsStateView(APIView):
    """COM-02/COM-04: o'qituvchi laboratoriya izoh kanalini ochadi yoki yopadi (audit bilan)."""

    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)
    throttle_classes = (StaffChatWriteThrottle,)

    @extend_schema(
        request=LabCommentsStateIn,
        responses={200: LabCommentsStateOut},
        summary="Laboratoriya izoh kanalini ochish/yopish",
    )
    def patch(self, request: Request, section_id: int, code: str) -> Response:
        visible_section_id(request.user, section_id)
        section = Section.objects.select_related("course").get(pk=section_id)
        topic = _topic_for_section(section, code)
        data = LabCommentsStateIn(data=request.data)
        data.is_valid(raise_exception=True)
        next_open = bool(data.validated_data["is_open"])
        actor = request.user
        assert isinstance(actor, User)  # noqa: S101
        with transaction.atomic():
            channel, created = LabCommentChannel.objects.select_for_update().get_or_create(
                section=section, topic=topic, defaults={"is_open": next_open}
            )
            prev_open = True if created else channel.is_open
            if created or prev_open != next_open:
                if not created:
                    channel.is_open = next_open
                    channel.save(update_fields=["is_open", "updated_at"])
                record(
                    Action.SECTION_SETTINGS_CHANGED,
                    actor=actor,
                    target=channel,
                    before={"is_open": prev_open, "topic": topic.code},
                    after={"is_open": next_open, "topic": topic.code},
                )
                realtime.publish_lab_state(section.pk, topic.code, next_open)
        return Response({"topic": topic.code, "is_open": next_open})


class SectionLabCommentMessageView(APIView):
    """COM-02/COM-04: laboratoriya izohini yumshoq o'chirish."""

    permission_classes = STAFF_OR_INSTRUCTOR
    throttle_classes = (StaffChatWriteThrottle,)

    @extend_schema(request=None, responses={204: None}, summary="Laboratoriya izohini o'chirish")
    def delete(self, request: Request, section_id: int, code: str, message_id: int) -> Response:
        visible_section_id(request.user, section_id)
        section = Section.objects.select_related("course").get(pk=section_id)
        topic = _topic_for_section(section, code)
        return _soft_delete(request, section_id, message_id, topic=topic)
