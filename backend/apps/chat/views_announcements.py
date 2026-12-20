"""E'lonlar API (COM-03; #674 da `views.py` dan ajratildi)."""

from __future__ import annotations

from typing import Any

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR, IsStudent
from apps.audit import record, text_digest
from apps.audit.models import Action
from apps.chat import realtime
from apps.chat.models import (
    ANNOUNCEMENT_MAX_LENGTH,
    Announcement,
)
from apps.chat.service import (
    ANNOUNCEMENTS_LIMIT,
    _own_section,
)
from apps.chat.throttles import (
    SectionAnnouncementThrottle,
)
from apps.sections.access import visible_section_id
from config.api import api_datetime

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
