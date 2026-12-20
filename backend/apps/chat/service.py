"""Chat yordamchilari: xabar chiqishi, keyset tarix, yuborish, yumshoq o'chirish (#674)."""

from __future__ import annotations

import json
from typing import Any

from django.db import transaction
from django.db.models import Exists, OuterRef, Q, QuerySet
from django.http import QueryDict
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response

from apps.accounts.models import User
from apps.accounts.profiles import photo_url
from apps.audit import record
from apps.audit.models import Action
from apps.chat import realtime
from apps.chat.images import InvalidChatImage, ProcessedImage, process_chat_image
from apps.chat.models import (
    TEXT_MAX_LENGTH,
    ChatImage,
    ChatMessage,
    ChatMessageRecipient,
    LabCommentChannel,
    MessageScope,
    participants_key,
)
from apps.chat.threads import hidden_by
from apps.courses.models import Topic
from apps.sections.models import Membership, Section
from apps.sections.sequence import Stage, ensure_unlocked
from apps.sections.settings import effective_settings
from config.api import api_datetime
from config.text import ensure_valid_text

PAGE_SIZE = 50


MAX_RECIPIENTS = 50


# COM-03: e'lonlar kam va qisqa umrli - eng yangilari, sahifalashsiz.
ANNOUNCEMENTS_LIMIT = 20


# PostgreSQL signed bigint chegarasi: `before` parametri bundan katta bo'lsa 500 emas, 400 (#421).
MAX_BEFORE_ID = (1 << 63) - 1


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
