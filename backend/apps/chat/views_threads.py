"""Suhbatlar ro'yxati va shaxsiy holat API (COM-07, COM-08; #573). Hisob — `apps.chat.threads`.

Talaba: `GET /api/me/chat/threads`, `PUT /api/me/chat/threads/{kalit}`,
`POST /api/me/chat/messages/{id}/hide`. Xodim (o'z guruhi): xuddi shular
`/api/sections/{id}/chat/...` ostida. Holat faqat o'ziniki; begona guruh — 404, begona xabar — 404,
guruhdan tashqari ishtirokchi — 400. Moderatsiya (COM-02) o'zgarmaydi.
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR, IsStudent
from apps.chat import realtime, threads
from apps.chat.models import ChatThreadState
from apps.chat.serializers import _MESSAGE_FIELDS
from apps.chat.service import _own_section, message_out
from apps.sections.access import visible_section
from apps.sections.models import Section


def _thread_fields() -> dict[str, serializers.Field[Any, Any, Any, Any]]:
    """#414: har chaqiruv — yangi Field obyektlari (bitta obyekt ikki joyda bo'lmasin)."""
    return {
        "key": serializers.CharField(),
        # `ChatMessage.scope` qiymatlari bilan bir xil (section | direct | lab) — alohida enum emas.
        "kind": serializers.CharField(),
        "peer_ids": serializers.ListField(child=serializers.IntegerField()),
        "topic": serializers.CharField(allow_null=True),
        "last_read_id": serializers.IntegerField(),
        "unread": serializers.IntegerField(),
        "muted": serializers.BooleanField(),
        "pinned": serializers.BooleanField(),
    }


ThreadListOut = inline_serializer(
    "ChatThreadList",
    {
        "threads": inline_serializer(
            "ChatThread",
            {
                **_thread_fields(),
                "last_message": inline_serializer(
                    "ChatThreadLastMessage", dict(_MESSAGE_FIELDS), allow_null=True
                ),
            },
            many=True,
        )
    },
)
ThreadStateOut = inline_serializer("ChatThreadState", _thread_fields())


class ChatStateThrottle(UserRateThrottle):
    """Holat (o'qildi, mute, pin, yashirish) — xabar yuborish limitidan alohida (NFR-16)."""

    scope = "chat-state"
    rate = "120/min"

    def get_rate(self) -> str:
        return self.rate

    def allow_request(self, request: Request, view: APIView) -> bool:
        return request.method == "GET" or super().allow_request(request, view)


class ThreadStateIn(serializers.Serializer[dict[str, Any]]):
    last_read_id = serializers.IntegerField(min_value=0, max_value=(1 << 63) - 1, required=False)
    muted = serializers.BooleanField(required=False)
    pinned = serializers.BooleanField(required=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if not attrs:
            raise ValidationError("Kamida bitta maydon: last_read_id, muted yoki pinned.")
        return attrs


def _kind(key: str) -> str:
    return key.split(":", 1)[0]


def _thread_out(key: str, state: ChatThreadState | None, unread: int) -> dict[str, Any]:
    kind = _kind(key)
    return {
        "key": key,
        "kind": kind,
        "peer_ids": [int(x) for x in key[7:].split(",")] if kind == "direct" else [],
        "topic": key[4:] if kind == "lab" else None,
        "last_read_id": state.last_read_id if state else 0,
        "unread": unread,
        "muted": bool(state and state.muted),
        "pinned": bool(state and state.pinned),
    }


def _user(request: Request) -> User:
    user = request.user
    assert isinstance(user, User)  # ruxsat klassi kafolatlaydi  # noqa: S101
    return user


def _list(section: Section, viewer: User) -> Response:
    items, states, last = threads.list_threads(section, viewer)
    out = []
    for t in items:
        message = last.get(t.last_id) if t.last_id else None
        out.append(
            {
                **_thread_out(t.key, states.get(t.key), t.unread),
                "last_message": message_out(message) if message is not None else None,
            }
        )
    return Response({"threads": out})


def _update(section: Section, viewer: User, key: str, request: Request) -> Response:
    data = ThreadStateIn(data=request.data)
    data.is_valid(raise_exception=True)
    try:
        threads.validate_key(section, viewer, key)
    except threads.InvalidThread as exc:
        raise ValidationError({"key": [str(exc)]}) from exc
    except threads.UnknownTopic as exc:
        raise NotFound from exc
    state = threads.update_state(section, viewer, key, **data.validated_data)
    if "last_read_id" in data.validated_data:
        realtime.publish_read(viewer.pk, key, state.last_read_id)
    unread = threads.unread_count(section, viewer, key, state.last_read_id)
    return Response(_thread_out(key, state, unread))


def _hide(section: Section, viewer: User, message_id: int) -> Response:
    if not threads.hide(section, viewer, message_id):
        raise NotFound
    realtime.publish_hidden(viewer.pk, message_id)
    return Response(status=status.HTTP_204_NO_CONTENT)


class MyThreadsView(APIView):
    permission_classes = (IsStudent,)
    throttle_classes = (ChatStateThrottle,)

    @extend_schema(responses={200: ThreadListOut}, summary="Suhbatlar ro'yxati (talaba)")
    def get(self, request: Request) -> Response:
        user = _user(request)
        return _list(_own_section(user), user)


class MyThreadView(APIView):
    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (ChatStateThrottle,)

    @extend_schema(
        request=ThreadStateIn,
        responses={200: ThreadStateOut},
        summary="Suhbat holati: o'qildi, ovozsiz, qadalgan (talaba)",
    )
    def put(self, request: Request, key: str) -> Response:
        user = _user(request)
        return _update(_own_section(user), user, key, request)


class MyMessageHideView(APIView):
    permission_classes = (IsStudent,)
    throttle_classes = (ChatStateThrottle,)

    @extend_schema(request=None, responses={204: None}, summary="Xabarni faqat menda o'chirish")
    def post(self, request: Request, message_id: int) -> Response:
        user = _user(request)
        return _hide(_own_section(user), user, message_id)


class SectionThreadsView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(responses={200: ThreadListOut}, summary="Suhbatlar ro'yxati (o'qituvchi)")
    def get(self, request: Request, section_id: int) -> Response:
        return _list(visible_section(request.user, section_id), _user(request))


class SectionThreadView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)
    throttle_classes = (ChatStateThrottle,)

    @extend_schema(
        request=ThreadStateIn,
        responses={200: ThreadStateOut},
        summary="Suhbat holati (o'qituvchi)",
    )
    def put(self, request: Request, section_id: int, key: str) -> Response:
        return _update(visible_section(request.user, section_id), _user(request), key, request)


class SectionMessageHideView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    throttle_classes = (ChatStateThrottle,)

    @extend_schema(
        request=None, responses={204: None}, summary="Xabarni faqat menda o'chirish (o'qituvchi)"
    )
    def post(self, request: Request, section_id: int, message_id: int) -> Response:
        return _hide(visible_section(request.user, section_id), _user(request), message_id)
