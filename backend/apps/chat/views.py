"""Guruh chati API (COM-01, COM-02, SET-05); e'lonlar va lab izohlari — alohida modullarda (#674).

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

Lab izohlari — `views_lab_comments.py`, e'lonlar — `views_announcements.py`, umumiy yordamchilar —
`service.py`, shakllar — `serializers.py`, limitlar — `throttles.py` (#674).
"""

from __future__ import annotations

from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR, IsStudent
from apps.chat.models import (
    ChatMessage,
    ChatMessageRecipient,
    MessageScope,
)
from apps.chat.serializers import (
    BEFORE,
    SCOPE_PARAM,
    ChatMessageIn,
    HistoryOut,
    MessageOut,
    RecipientsOut,
)
from apps.chat.service import (
    _history,
    _own_section,
    _post,
    _soft_delete,
)
from apps.chat.throttles import (
    ChatThrottle,
    SectionChatThrottle,
    StaffChatWriteThrottle,
)
from apps.sections.access import visible_section_id, visible_sections
from apps.sections.models import Membership, Section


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
