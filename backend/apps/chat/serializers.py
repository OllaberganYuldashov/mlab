"""Chat API shakllari: xabar, tarix, lab izohlari, qabul qiluvchilar (OpenAPI; #674)."""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import OpenApiParameter, inline_serializer
from rest_framework import serializers

from apps.chat.models import (
    TEXT_MAX_LENGTH,
    MessageScope,
)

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
