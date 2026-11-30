"""Guruh chati API (COM-01, SET-05).

Talaba: `GET/POST /api/me/chat` — faqat o'zi tasdiqlangan a'zo bo'lgan guruh (ID so'rovdan
olinmaydi — IDOR yo'q). O'qituvchi va admin: `GET/POST /api/sections/{id}/chat` — `sections_for`
(begona — 404). Tarix — keyset: `?before=<id>`, eng yangisi birinchi, `PAGE_SIZE` tadan;
`next_before` — keyingi sahifa.
SET-05: chat o'chiq bo'lsa talaba yoza olmaydi (403 `chat_disabled`), o'qituvchi yozadi.
Talabaga flood limiti — `ChatThrottle`. O'chirilgan xabar matni javobda bo'sh.
"""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.accounts.permissions import IsStudent
from apps.chat import realtime
from apps.chat.models import TEXT_MAX_LENGTH, ChatMessage
from apps.sections.member_views import STAFF_OR_INSTRUCTOR, _visible_section_id
from apps.sections.models import Membership, Section
from apps.sections.settings import effective_settings

PAGE_SIZE = 50


class ChatThrottle(UserRateThrottle):
    """Faqat yozish (POST) va faqat talaba: daqiqada 10 xabar."""

    scope = "chat"
    rate = "10/min"

    def get_rate(self) -> str:
        return self.rate

    def allow_request(self, request: Request, view: APIView) -> bool:
        user = request.user
        if request.method != "POST" or getattr(user, "role", None) != Role.STUDENT:
            return True
        return super().allow_request(request, view)


AuthorOut = inline_serializer(
    "ChatAuthor",
    {
        "id": serializers.IntegerField(),
        "full_name": serializers.CharField(),
        "role": serializers.CharField(),
    },
)
MessageOut = inline_serializer(
    "ChatMessage",
    {
        "id": serializers.IntegerField(),
        "text": serializers.CharField(),
        "author": AuthorOut,
        "created_at": serializers.DateTimeField(),
        "deleted": serializers.BooleanField(),
    },
)
HistoryOut = inline_serializer(
    "ChatHistory",
    {
        "messages": serializers.ListField(child=MessageOut),
        "next_before": serializers.IntegerField(allow_null=True),
        "chat_enabled": serializers.BooleanField(),
    },
)
BEFORE = OpenApiParameter("before", int, required=False, description="Shu ID dan eskilari")


class ChatMessageIn(serializers.Serializer[dict[str, Any]]):
    text = serializers.CharField(max_length=TEXT_MAX_LENGTH, trim_whitespace=True)


def message_out(message: ChatMessage) -> dict[str, Any]:
    author = message.author
    deleted = message.deleted_at is not None
    return {
        "id": message.pk,
        "text": "" if deleted else message.text,
        "author": {"id": author.pk, "full_name": author.full_name, "role": author.role},
        "created_at": message.created_at.isoformat(),
        "deleted": deleted,
    }


def _history(section: Section, request: Request) -> Response:
    raw = request.query_params.get("before")
    rows: QuerySet[ChatMessage] = (
        ChatMessage.objects.filter(section=section)
        .select_related("author")
        .only(
            "id",
            "text",
            "created_at",
            "deleted_at",
            "author__id",
            "author__full_name",
            "author__role",
        )
        .order_by("-id")
    )
    if raw is not None:
        if not raw.isdigit():
            raise ValidationError({"before": ["Butun son bo'lishi kerak."]})
        rows = rows.filter(id__lt=int(raw))
    page = list(rows[: PAGE_SIZE + 1])
    more = len(page) > PAGE_SIZE
    page = page[:PAGE_SIZE]
    return Response(
        {
            "messages": [message_out(m) for m in page],
            "next_before": page[-1].pk if more else None,
            "chat_enabled": effective_settings(section).chat_enabled,
        }
    )


def _post(section: Section, request: Request, *, student: bool) -> Response:
    data = ChatMessageIn(data=request.data)
    data.is_valid(raise_exception=True)
    if student and not effective_settings(section).chat_enabled:
        return Response(
            {"code": "chat_disabled", "detail": "Guruh chati yopiq."},
            status=status.HTTP_403_FORBIDDEN,
        )
    author = request.user
    assert isinstance(author, User)  # ruxsat klassi kafolatlaydi  # noqa: S101
    message = ChatMessage.objects.create(
        section=section, author=author, text=data.validated_data["text"]
    )
    body = message_out(message)
    realtime.publish(section.pk, body)
    return Response(body, status=status.HTTP_201_CREATED)


def _own_section(user: Any) -> Section:
    membership = (
        Membership.objects.approved().filter(student=user).select_related("section__course").first()
    )
    if membership is None:
        raise PermissionDenied("Siz hali tasdiqlangan guruh a'zosi emassiz.")
    return membership.section


class MyChatView(APIView):
    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (ChatThrottle,)

    @extend_schema(parameters=[BEFORE], responses={200: HistoryOut}, summary="Guruh chati tarixi")
    def get(self, request: Request) -> Response:
        return _history(_own_section(request.user), request)

    @extend_schema(
        request=ChatMessageIn, responses={201: MessageOut}, summary="Guruh chatiga yozish"
    )
    def post(self, request: Request) -> Response:
        return _post(_own_section(request.user), request, student=True)


class SectionChatView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)

    def _section(self, request: Request, section_id: int) -> Section:
        _visible_section_id(request.user, section_id)
        return Section.objects.select_related("course").get(pk=section_id)

    @extend_schema(
        parameters=[BEFORE], responses={200: HistoryOut}, summary="Guruh chati (o'qituvchi)"
    )
    def get(self, request: Request, section_id: int) -> Response:
        return _history(self._section(request, section_id), request)

    @extend_schema(
        request=ChatMessageIn,
        responses={201: MessageOut},
        summary="Guruh chatiga yozish (o'qituvchi)",
    )
    def post(self, request: Request, section_id: int) -> Response:
        return _post(self._section(request, section_id), request, student=False)
