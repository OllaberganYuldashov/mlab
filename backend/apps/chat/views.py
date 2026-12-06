"""Guruh chati va e'lonlar API (COM-01..03, SET-05).

Talaba: `GET/POST /api/me/chat` — faqat o'zi tasdiqlangan a'zo bo'lgan guruh (ID so'rovdan
olinmaydi — IDOR yo'q). O'qituvchi va admin: `GET/POST /api/sections/{id}/chat` — `sections_for`
(begona — 404). Tarix — keyset: `?before=<id>`, eng yangisi birinchi, `PAGE_SIZE` tadan;
`next_before` — keyingi sahifa.
SET-05: chat o'chiq bo'lsa talaba yoza olmaydi (403 `chat_disabled`), o'qituvchi yozadi.
Talabaga flood limiti — `ChatThrottle`. O'chirilgan xabar matni javobda bo'sh.
COM-02: `DELETE /api/sections/{id}/chat/{message_id}` — xodim xabarni yumshoq o'chiradi (audit,
real vaqt); chatni yopish/ochish — guruh sozlamasi `chat_enabled` (`settings_views`, audit bor).
COM-03: e'lonlar — `GET /api/me/announcements` (talaba, o'z guruhi), xodimga
`GET/POST /api/sections/{id}/announcements` va `PATCH/DELETE .../{announcement_id}`.
Boshqa guruh obyekti o'z guruhi URL'i orqali ham 404 (filtr `section` bo'yicha).
"""

from __future__ import annotations

from typing import Any

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.accounts.permissions import IsStudent
from apps.audit import record, text_digest
from apps.audit.models import Action
from apps.chat import realtime
from apps.chat.models import (
    ANNOUNCEMENT_MAX_LENGTH,
    TEXT_MAX_LENGTH,
    Announcement,
    ChatMessage,
)
from apps.sections.member_views import STAFF_OR_INSTRUCTOR, _visible_section_id
from apps.sections.models import Membership, Section
from apps.sections.settings import effective_settings
from config.api import UserSettingThrottle

PAGE_SIZE = 50
# COM-03: e'lonlar kam va qisqa umrli — eng yangilari, sahifalashsiz.
ANNOUNCEMENTS_LIMIT = 20
# PostgreSQL signed bigint chegarasi: `before` parametri bundan katta bo'lsa 500 emas, 400 (#421).
MAX_BEFORE_ID = (1 << 63) - 1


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
        if not (raw.isascii() and raw.isdigit()):
            raise ValidationError({"before": ["Butun son bo'lishi kerak."]})
        before_id = int(raw)
        if before_id < 1 or before_id > MAX_BEFORE_ID:
            raise ValidationError({"before": ["Butun son bo'lishi kerak."]})
        rows = rows.filter(id__lt=before_id)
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


class SectionChatThrottle(UserSettingThrottle):
    scope = "section-chat"
    setting_name = "SECTION_CHAT_RATE"
    methods = ("POST",)


class SectionAnnouncementThrottle(UserSettingThrottle):
    scope = "section-announcement"
    setting_name = "SECTION_ANNOUNCEMENT_RATE"
    methods = ("POST",)


class SectionChatView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)
    throttle_classes = (SectionChatThrottle,)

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


class SectionChatMessageView(APIView):
    """COM-02: xodim xabarni yumshoq o'chiradi. Takror o'chirish — 204, audit qayta yozilmaydi."""

    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(request=None, responses={204: None}, summary="Chat xabarini o'chirish")
    def delete(self, request: Request, section_id: int, message_id: int) -> Response:
        _visible_section_id(request.user, section_id)
        with transaction.atomic():
            message = (
                ChatMessage.objects.select_for_update()
                .filter(section_id=section_id, pk=message_id)
                .first()
            )
            if message is None:
                raise NotFound
            if message.deleted_at is None:
                message.deleted_at = timezone.now()
                message.save(update_fields=["deleted_at"])
                actor = request.user
                assert isinstance(actor, User)  # ruxsat klassi kafolatlaydi  # noqa: S101
                record(
                    Action.CHAT_MESSAGE_DELETED,
                    actor=actor,
                    target=message,
                    before={"author_id": message.author_id, "section_id": section_id},
                )
                realtime.publish(section_id, message_out(message))
        return Response(status=status.HTTP_204_NO_CONTENT)


# --- COM-03: e'lonlar ---

AnnouncementOut = inline_serializer(
    "Announcement",
    {
        "id": serializers.IntegerField(),
        "text": serializers.CharField(),
        "author": serializers.CharField(),
        "created_at": serializers.DateTimeField(),
        "updated_at": serializers.DateTimeField(),
    },
)
AnnouncementsOut = inline_serializer(
    "Announcements", {"announcements": serializers.ListField(child=AnnouncementOut)}
)


class AnnouncementIn(serializers.Serializer[dict[str, Any]]):
    text = serializers.CharField(max_length=ANNOUNCEMENT_MAX_LENGTH, trim_whitespace=True)


def announcement_out(item: Announcement) -> dict[str, Any]:
    return {
        "id": item.pk,
        "text": item.text,
        "author": item.author.full_name,
        "created_at": item.created_at.isoformat(),
        "updated_at": item.updated_at.isoformat(),
    }


def _announcements(section_id: int) -> Response:
    rows = (
        Announcement.objects.filter(section_id=section_id)
        .select_related("author")
        .only("id", "text", "created_at", "updated_at", "author__id", "author__full_name")
        .order_by("-id")[:ANNOUNCEMENTS_LIMIT]
    )
    return Response({"announcements": [announcement_out(a) for a in rows]})


def _text(request: Request) -> str:
    data = AnnouncementIn(data=request.data)
    data.is_valid(raise_exception=True)
    return str(data.validated_data["text"])


class MyAnnouncementsView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(responses={200: AnnouncementsOut}, summary="Guruh e'lonlari")
    def get(self, request: Request) -> Response:
        return _announcements(_own_section(request.user).pk)


def _ann_audit(item: Announcement) -> dict[str, Any]:
    return {"section_id": item.section_id, **text_digest(item.text)}


class SectionAnnouncementsView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)
    throttle_classes = (SectionAnnouncementThrottle,)

    @extend_schema(responses={200: AnnouncementsOut}, summary="Guruh e'lonlari (o'qituvchi)")
    def get(self, request: Request, section_id: int) -> Response:
        _visible_section_id(request.user, section_id)
        return _announcements(section_id)

    @extend_schema(request=AnnouncementIn, responses={201: AnnouncementOut}, summary="E'lon berish")
    def post(self, request: Request, section_id: int) -> Response:
        _visible_section_id(request.user, section_id)
        text = _text(request)
        author = request.user
        assert isinstance(author, User)  # ruxsat klassi kafolatlaydi  # noqa: S101
        with transaction.atomic():
            item = Announcement.objects.create(section_id=section_id, author=author, text=text)
            record(
                Action.ANNOUNCEMENT_CREATED,
                actor=author,
                target=item,
                after=_ann_audit(item),
            )
        realtime.announcements_changed(section_id)
        return Response(announcement_out(item), status=status.HTTP_201_CREATED)


class SectionAnnouncementView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)

    def _item(
        self, request: Request, section_id: int, announcement_id: int, *, lock: bool = False
    ) -> Announcement:
        _visible_section_id(request.user, section_id)
        qs = Announcement.objects.select_related("author").filter(
            section_id=section_id, pk=announcement_id
        )
        if lock:
            qs = qs.select_for_update()
        item = qs.first()
        if item is None:
            raise NotFound
        return item

    @extend_schema(
        request=AnnouncementIn, responses={200: AnnouncementOut}, summary="E'lonni tahrirlash"
    )
    def patch(self, request: Request, section_id: int, announcement_id: int) -> Response:
        new_text = _text(request)
        actor = request.user
        assert isinstance(actor, User)  # ruxsat klassi kafolatlaydi  # noqa: S101
        with transaction.atomic():
            item = self._item(request, section_id, announcement_id, lock=True)
            before = _ann_audit(item)
            item.text = new_text
            item.save(update_fields=["text", "updated_at"])
            record(
                Action.ANNOUNCEMENT_UPDATED,
                actor=actor,
                target=item,
                before=before,
                after=_ann_audit(item),
            )
        realtime.announcements_changed(section_id)
        return Response(announcement_out(item))

    @extend_schema(request=None, responses={204: None}, summary="E'lonni o'chirish")
    def delete(self, request: Request, section_id: int, announcement_id: int) -> Response:
        actor = request.user
        assert isinstance(actor, User)  # ruxsat klassi kafolatlaydi  # noqa: S101
        with transaction.atomic():
            item = self._item(request, section_id, announcement_id, lock=True)
            record(
                Action.ANNOUNCEMENT_DELETED,
                actor=actor,
                target=item,
                before=_ann_audit(item),
            )
            item.delete()
        realtime.announcements_changed(section_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
