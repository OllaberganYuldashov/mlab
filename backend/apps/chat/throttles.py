"""Chat va e'lonlar flood limitlari (COM-01..03; #674 da `views.py` dan ajratildi)."""

from __future__ import annotations

from rest_framework.request import Request
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import Role
from config.api import UserSettingThrottle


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


class SectionChatThrottle(UserSettingThrottle):
    scope = "section-chat"
    setting_name = "SECTION_CHAT_RATE"
    methods = ("POST",)


class SectionAnnouncementThrottle(UserSettingThrottle):
    scope = "section-announcement"
    setting_name = "SECTION_ANNOUNCEMENT_RATE"
    methods = ("POST",)
