"""Guruh chati va e'lonlar API (COM-01..03, SET-05).

Talaba: `GET/POST /api/me/chat` — faqat o'zi tasdiqlangan a'zo bo'lgan guruh (ID so'rovdan
olinmaydi — IDOR yo'q). O'qituvchi va admin: `GET/POST /api/sections/{id}/chat` — `visible_sections`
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

import json
from typing import Any

from django.db import transaction
from django.db.models import Exists, OuterRef, Q, QuerySet
from django.http import HttpResponse, QueryDict
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR, IsStudent
from apps.accounts.profiles import photo_url
from apps.audit import record, text_digest
from apps.audit.models import Action
from apps.chat import realtime
from apps.chat.images import InvalidChatImage, ProcessedImage, process_chat_image
from apps.chat.models import (
    ANNOUNCEMENT_MAX_LENGTH,
    TEXT_MAX_LENGTH,
    Announcement,
    ChatImage,
    ChatMessage,
    ChatMessageRecipient,
    LabCommentChannel,
    MessageScope,
    participants_key,
)
from apps.chat.threads import hidden_by
from apps.courses.models import Topic
from apps.sections.access import visible_section_id, visible_sections
from apps.sections.models import Membership, Section
from apps.sections.sequence import Stage, ensure_unlocked
from apps.sections.settings import effective_settings
from config.api import UserSettingThrottle, api_datetime
from config.text import ensure_valid_text

PAGE_SIZE = 50
MAX_RECIPIENTS = 50
# COM-03: e'lonlar kam va qisqa umrli - eng yangilari, sahifalashsiz.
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


class StaffChatWriteThrottle(UserRateThrottle):
    """Xodim yozish/moderatsiya amallari uchun flood himoyasi."""

    scope = "chat-staff"
    rate = "60/min"

    def get_rate(self) -> str:
        return self.rate

    def allow_request(self, request: Request, view: APIView) -> bool:
        user = request.user
        if request.method not in ("POST", "PATCH", "DELETE") or getattr(user, "role", None) in (
            None,
            Role.STUDENT,
        ):
            return True
        return super().allow_request(request, view)


_AUTHOR_FIELDS: dict[str, serializers.Field[Any, Any, Any, Any]] = {
    "id": serializers.IntegerField(),
    "full_name": serializers.CharField(),
    "role": serializers.CharField(),
    # AUTH-09: avatar (faqat ism va rasm — email/telefon chatda ko'rinmaydi)
    "photo_url": serializers.CharField(allow_null=True),
}
_MESSAGE_FIELDS: dict[str, serializers.Field[Any, Any, Any, Any]] = {
    "id": serializers.IntegerField(),
    "text": serializers.CharField(),
    "author": inline_serializer("ChatAuthor", _AUTHOR_FIELDS),
    "created_at": serializers.DateTimeField(),
    "deleted": serializers.BooleanField(),
    "scope": serializers.ChoiceField(choices=MessageScope.values),
    "topic": serializers.CharField(allow_null=True),
    "recipient_ids": serializers.ListField(child=serializers.IntegerField()),
    "image_url": serializers.CharField(allow_null=True),
}
MessageOut = inline_serializer("ChatMessage", _MESSAGE_FIELDS)
HistoryOut = inline_serializer(
    "ChatHistory",
    {
        "messages": inline_serializer("ChatHistoryMessage", _MESSAGE_FIELDS, many=True),
        "next_before": serializers.IntegerField(allow_null=True),
        "chat_enabled": serializers.BooleanField(),
    },
)
LabCommentsOut = inline_serializer(
    "LabCommentsOut",
    {
        "messages": inline_serializer("LabCommentMessage", _MESSAGE_FIELDS, many=True),
        "next_before": serializers.IntegerField(allow_null=True),
        "is_open": serializers.BooleanField(),
    },
)
LabCommentsStateOut = inline_serializer(
    "LabCommentsStateOut",
    {
        "topic": serializers.CharField(),
        "is_open": serializers.BooleanField(),
    },
)
RecipientsOut = inline_serializer(
    "ChatRecipientsOut",
    {"recipients": inline_serializer("ChatRecipientItem", _AUTHOR_FIELDS, many=True)},
)
BEFORE = OpenApiParameter("before", int, required=False, description="Shu ID dan eskilari")
SCOPE_PARAM = OpenApiParameter(
    "scope",
    str,
    required=False,
    enum=[MessageScope.SECTION, MessageScope.DIRECT],
    description="Faqat guruh yoki shaxsiy xabarlar",
)


class ChatMessageIn(serializers.Serializer[dict[str, Any]]):
    text = serializers.CharField(
        max_length=TEXT_MAX_LENGTH, trim_whitespace=True, required=False, allow_blank=True
    )
    recipient_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), required=False
    )
    image = serializers.FileField(required=False, allow_null=True)


class LabCommentsStateIn(serializers.Serializer[dict[str, Any]]):
    is_open = serializers.BooleanField()


def message_out(
    message: ChatMessage, recipients_override: list[int] | None = None
) -> dict[str, Any]:
    author = message.author
    deleted = message.deleted_at is not None
    topic_code = message.topic.code if message.topic_id and message.topic else None
    if deleted or message.scope != MessageScope.DIRECT:
        recipients: list[int] = []
    elif recipients_override is not None:
        recipients = list(recipients_override)
    else:
        recipients = sorted(link.user_id for link in message.recipient_links.all())
    return {
        "id": message.pk,
        "text": "" if deleted else message.text,
        "author": {
            "id": author.pk,
            "full_name": author.full_name,
            "role": author.role,
            "photo_url": photo_url(author),
        },
        "created_at": api_datetime(message.created_at),
        "deleted": deleted,
        "scope": message.scope,
        "topic": topic_code,
        "recipient_ids": recipients,
        "image_url": (
            f"/api/chat/images/{message.pk}" if message.has_image and not deleted else None
        ),
    }


def _before_filter(rows: QuerySet[ChatMessage], request: Request) -> QuerySet[ChatMessage]:
    raw = request.query_params.get("before")
    if raw is None:
        return rows
    if not (raw.isascii() and raw.isdigit()):
        raise ValidationError({"before": ["Butun son bo'lishi kerak."]})
    before_id = int(raw)
    if before_id < 1 or before_id > MAX_BEFORE_ID:
        raise ValidationError({"before": ["Butun son bo'lishi kerak."]})
    return rows.filter(id__lt=before_id)


def _history(section: Section, request: Request, *, viewer: User) -> Response:
    is_recipient = ChatMessageRecipient.objects.filter(message_id=OuterRef("pk"), user=viewer)
    rows: QuerySet[ChatMessage] = (
        ChatMessage.objects.filter(
            section=section,
            scope__in=[MessageScope.SECTION, MessageScope.DIRECT],
        )
        .filter(Q(scope=MessageScope.SECTION) | Q(author=viewer) | Exists(is_recipient))
        .exclude(Exists(hidden_by(viewer)))  # COM-08: "faqat menda o'chirish"
        .select_related("author", "author__profile_photo", "topic")
        .prefetch_related("recipient_links")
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
        .order_by("-id")
    )
    scope_filter = request.query_params.get("scope")
    if scope_filter is not None:
        if scope_filter not in (MessageScope.SECTION, MessageScope.DIRECT):
            raise ValidationError({"scope": ["Faqat 'section' yoki 'direct' bo'lishi mumkin."]})
        rows = rows.filter(scope=scope_filter)
    rows = _before_filter(rows, request)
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


def _parse_recipient_ids(request: Request, *, allow: bool) -> list[int] | None:
    if "recipient_ids" not in request.data:
        return None
    if not allow:
        raise ValidationError({"recipient_ids": ["Bu kanalda shaxsiy qabul qiluvchi bo'lmaydi."]})
    raw: Any
    if isinstance(request.data, QueryDict):
        items = request.data.getlist("recipient_ids")
        if len(items) == 1 and items[0].strip().startswith("["):
            try:
                raw = json.loads(items[0])
            except ValueError as exc:
                raise ValidationError(
                    {"recipient_ids": ["Butun sonlar ro'yxati bo'lishi kerak."]}
                ) from exc
        else:
            raw = []
            for item in items:
                s = str(item).strip()
                if not (s.isascii() and s.isdigit()):
                    raise ValidationError({"recipient_ids": ["Har bir ID butun son bo'lsin."]})
                raw.append(int(s))
    else:
        raw = request.data.get("recipient_ids")

    if not isinstance(raw, list) or not raw or len(raw) > MAX_RECIPIENTS:
        raise ValidationError({"recipient_ids": [f"1 dan {MAX_RECIPIENTS} gacha qabul qiluvchi."]})
    out: list[int] = []
    for item in raw:
        if type(item) is not int or item < 1:
            raise ValidationError({"recipient_ids": ["Har bir ID musbat butun son bo'lsin."]})
        if item not in out:
            out.append(item)
    return out


def _validate_recipients(section: Section, author: User, recipient_ids: list[int]) -> list[int]:
    if author.pk in recipient_ids:
        raise ValidationError({"recipient_ids": ["O'zingizni qabul qiluvchi qilib bo'lmaydi."]})
    allowed = set(
        Membership.objects.approved().filter(section=section).values_list("student_id", flat=True)
    )
    allowed.add(section.instructor_id)
    if any(uid not in allowed for uid in recipient_ids):
        raise ValidationError(
            {"recipient_ids": ["Faqat guruh a'zolari va o'qituvchiga yuborish mumkin."]}
        )
    return sorted(recipient_ids)


def _parse_message_inputs(
    request: Request, *, allow_recipients: bool
) -> tuple[str, ProcessedImage | None, list[int] | None]:
    raw_text = request.data.get("text", "")
    if raw_text is None:
        raw_text = ""
    if not isinstance(raw_text, str):
        raise ValidationError({"text": ["Matn satr bo'lishi kerak."]})
    text = ensure_valid_text(raw_text.strip(), "text")
    if len(text) > TEXT_MAX_LENGTH:
        raise ValidationError({"text": [f"Matn {TEXT_MAX_LENGTH} belgidan oshmasligi kerak."]})

    uploaded = request.FILES.get("image")
    processed: ProcessedImage | None = None
    if uploaded is not None:
        try:
            processed = process_chat_image(uploaded)
        except InvalidChatImage as exc:
            raise ValidationError({"image": [str(exc)]}) from exc

    if not text and processed is None:
        raise ValidationError({"text": ["Xabar matni yoki rasm bo'lishi kerak."]})

    recipient_ids = _parse_recipient_ids(request, allow=allow_recipients)
    return text, processed, recipient_ids


def _post(
    section: Section,
    request: Request,
    *,
    student: bool,
    topic: Topic | None = None,
) -> Response:
    if student:
        if topic is None and not effective_settings(section).chat_enabled:
            return Response(
                {"code": "chat_disabled", "detail": "Guruh chati yopiq."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if topic is not None and not _lab_channel_open(section, topic):
            return Response(
                {"code": "lab_comments_closed", "detail": "Laboratoriya izohlari yopiq."},
                status=status.HTTP_403_FORBIDDEN,
            )

    text, processed, raw_recipients = _parse_message_inputs(
        request, allow_recipients=(topic is None)
    )
    author = request.user
    assert isinstance(author, User)  # ruxsat klassi kafolatlaydi  # noqa: S101

    recipients: list[int] = []
    if topic is not None:
        scope = MessageScope.LAB
    elif raw_recipients is not None:
        recipients = _validate_recipients(section, author, raw_recipients)
        scope = MessageScope.DIRECT
    else:
        scope = MessageScope.SECTION

    with transaction.atomic():
        message = ChatMessage.objects.create(
            section=section,
            author=author,
            scope=scope,
            topic=topic,
            text=text,
            has_image=processed is not None,
            participants=(
                participants_key([author.pk, *recipients]) if scope == MessageScope.DIRECT else ""
            ),
        )
        if processed is not None:
            ChatImage.objects.create(
                message=message,
                content_type=processed.content_type,
                sha256=processed.sha256,
                size=processed.size,
                width=processed.width,
                height=processed.height,
                data=processed.data,
            )
        if recipients:
            ChatMessageRecipient.objects.bulk_create(
                [ChatMessageRecipient(message=message, user_id=uid) for uid in recipients]
            )

    body = message_out(message, recipients_override=recipients)
    if scope == MessageScope.DIRECT:
        realtime.publish_direct(section.pk, [author.pk, *recipients], body)
    else:
        realtime.publish(section.pk, body)
    return Response(body, status=status.HTTP_201_CREATED)


def _own_section(user: Any) -> Section:
    membership = (
        Membership.objects.approved().filter(student=user).select_related("section__course").first()
    )
    if membership is None:
        raise PermissionDenied("Siz hali tasdiqlangan guruh a'zosi emassiz.")
    return membership.section


def _topic_for_section(section: Section, code: str) -> Topic:
    topic = Topic.objects.filter(course_id=section.course_id, code=code).first()
    if topic is None:
        raise NotFound
    return topic


def _student_lab_topic(request: Request, section: Section, code: str) -> Topic:
    """ACC-13 (#571): talabaga laboratoriya izohlari ham laboratoriya bilan birga ochiladi."""
    topic = _topic_for_section(section, code)
    assert isinstance(request.user, User)  # IsStudent kafolatlaydi  # noqa: S101
    ensure_unlocked(request.user, section, topic, Stage.LAB)
    return topic


def _lab_channel_open(section: Section, topic: Topic) -> bool:
    channel = LabCommentChannel.objects.filter(section=section, topic=topic).only("is_open").first()
    return True if channel is None else channel.is_open


def _soft_delete(
    request: Request,
    section_id: int,
    message_id: int,
    *,
    topic: Topic | None = None,
) -> Response:
    with transaction.atomic():
        qs = ChatMessage.objects.select_for_update(of=("self",)).filter(
            section_id=section_id, pk=message_id
        )
        if topic is not None:
            qs = qs.filter(scope=MessageScope.LAB, topic=topic)
        message = qs.select_related("author", "topic").first()
        if message is None:
            raise NotFound
        if message.deleted_at is None:
            message.deleted_at = timezone.now()
            message.save(update_fields=["deleted_at"])
            actor = request.user
            assert isinstance(actor, User)  # ruxsat klassi kafolatlaydi  # noqa: S101
            before: dict[str, Any] = {"author_id": message.author_id, "section_id": section_id}
            if message.scope != MessageScope.SECTION:
                before["scope"] = message.scope
            if message.topic is not None:
                before["topic"] = message.topic.code
            record(
                Action.CHAT_MESSAGE_DELETED,
                actor=actor,
                target=message,
                before=before,
            )
            body = message_out(message, recipients_override=[])
            if message.scope == MessageScope.DIRECT:
                targets = list(
                    ChatMessageRecipient.objects.filter(message=message).values_list(
                        "user_id", flat=True
                    )
                )
                realtime.publish_direct(section_id, [message.author_id, *targets], body)
            else:
                realtime.publish(section_id, body)
    return Response(status=status.HTTP_204_NO_CONTENT)


class MyChatView(APIView):
    permission_classes = (IsStudent,)
    parser_classes = (JSONParser, MultiPartParser, FormParser)
    throttle_classes = (ChatThrottle,)

    @extend_schema(
        parameters=[BEFORE, SCOPE_PARAM],
        responses={200: HistoryOut},
        summary="Guruh chati tarixi",
    )
    def get(self, request: Request) -> Response:
        user = request.user
        assert isinstance(user, User)  # noqa: S101
        return _history(_own_section(user), request, viewer=user)

    @extend_schema(
        request=ChatMessageIn, responses={201: MessageOut}, summary="Guruh chatiga yozish"
    )
    def post(self, request: Request) -> Response:
        return _post(_own_section(request.user), request, student=True)


class MyChatRecipientsView(APIView):
    """COM-04: shaxsiy xabar yuborish uchun o'z guruhi o'qituvchisi va kursdoshlar ro'yxati."""

    permission_classes = (IsStudent,)

    @extend_schema(responses={200: RecipientsOut}, summary="Guruh chati qabul qiluvchilari")
    def get(self, request: Request) -> Response:
        user = request.user
        assert isinstance(user, User)  # noqa: S101
        section = _own_section(user)
        peers = (
            Membership.objects.approved()
            .filter(section=section)
            .exclude(student=user)
            .select_related("student")
            .order_by("student__full_name", "student_id")
        )
        instructor = section.instructor
        recipients = [
            {"id": instructor.pk, "full_name": instructor.full_name, "role": instructor.role},
            *[
                {
                    "id": m.student.pk,
                    "full_name": m.student.full_name,
                    "role": m.student.role,
                }
                for m in peers
            ],
        ]
        return Response({"recipients": recipients})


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
    parser_classes = (JSONParser, MultiPartParser, FormParser)
    throttle_classes = (StaffChatWriteThrottle, SectionChatThrottle)

    def _section(self, request: Request, section_id: int) -> Section:
        visible_section_id(request.user, section_id)
        return Section.objects.select_related("course").get(pk=section_id)

    @extend_schema(
        parameters=[BEFORE, SCOPE_PARAM],
        responses={200: HistoryOut},
        summary="Guruh chati (o'qituvchi)",
    )
    def get(self, request: Request, section_id: int) -> Response:
        user = request.user
        assert isinstance(user, User)  # noqa: S101
        return _history(self._section(request, section_id), request, viewer=user)

    @extend_schema(
        request=ChatMessageIn,
        responses={201: MessageOut},
        summary="Guruh chatiga yozish (o'qituvchi)",
    )
    def post(self, request: Request, section_id: int) -> Response:
        return _post(self._section(request, section_id), request, student=False)


class SectionChatMessageView(APIView):
    """COM-02: xodim xabarni yumshoq o'chiradi. Takror o'chirish - 204, audit qayta yozilmaydi."""

    permission_classes = STAFF_OR_INSTRUCTOR
    throttle_classes = (StaffChatWriteThrottle,)

    @extend_schema(request=None, responses={204: None}, summary="Chat xabarini o'chirish")
    def delete(self, request: Request, section_id: int, message_id: int) -> Response:
        visible_section_id(request.user, section_id)
        return _soft_delete(request, section_id, message_id)


class ChatImageView(APIView):
    """COM-04: chat rasmi - faqat xabarni ko'rishga haqli foydalanuvchilar ko'radi (IDOR)."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        responses={(200, "image/*"): OpenApiTypes.BINARY},
        summary="Chat rasmi (ruxsat tekshiruvi bilan)",
    )
    def get(self, request: Request, message_id: int) -> HttpResponse:
        user = request.user
        if not isinstance(user, User):
            raise NotFound
        message = (
            ChatMessage.objects.select_related("image")
            .filter(pk=message_id, deleted_at__isnull=True, has_image=True)
            .first()
        )
        image = getattr(message, "image", None) if message else None
        if message is None or image is None:
            raise NotFound
        if message.scope == MessageScope.DIRECT:
            allowed = (
                message.author_id == user.pk
                or ChatMessageRecipient.objects.filter(message=message, user=user).exists()
            )
            if not allowed:
                raise NotFound
        elif user.role == Role.STUDENT:
            if (
                not Membership.objects.approved()
                .filter(section_id=message.section_id, student=user)
                .exists()
            ):
                raise NotFound
        elif not visible_sections(user).filter(pk=message.section_id).exists():
            raise NotFound

        response = HttpResponse(bytes(image.data), content_type=image.content_type)
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        response["Content-Disposition"] = "inline"
        # #494: chuqur himoya — rasm URL'i hujjat sifatida ochilsa ham skript va ulanish yo'q.
        response["Content-Security-Policy"] = "sandbox; default-src 'none'"
        return response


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
        "created_at": api_datetime(item.created_at),
        "updated_at": api_datetime(item.updated_at),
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
        visible_section_id(request.user, section_id)
        return _announcements(section_id)

    @extend_schema(request=AnnouncementIn, responses={201: AnnouncementOut}, summary="E'lon berish")
    def post(self, request: Request, section_id: int) -> Response:
        visible_section_id(request.user, section_id)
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
        visible_section_id(request.user, section_id)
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
            item.updated_at = timezone.now()  # #565: auto_now yo'q — tahrir vaqti shu yerda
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
