"""AUTH-04: vaqtinchalik parol bilan kirgan foydalanuvchi parolni almashtirmaguncha boshqa
joyga kira olmaydi. Middleware darajasida — har yangi API yoki admin sahifasi avtomatik
himoyalangan (view'da unutib bo'lmaydi).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from asgiref.sync import iscoroutinefunction, markcoroutinefunction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.utils.translation import gettext as _

ALLOWED_PATHS = frozenset(
    {
        "/api/auth/csrf",
        "/api/auth/me",
        "/api/auth/logout",
        "/api/auth/change-password",
        "/admin/password_change/",
        "/admin/password_change/done/",
        "/admin/logout/",
        "/admin/login/",
        "/healthz",
        "/readyz",
    }
)


class PasswordChangeRequiredMiddleware:
    """Sync va async (#475): async yo'lda foydalanuvchi `await request.auser()` bilan olinadi —
    async kontekstda sinxron `request.user` (DB so'rovi) chaqirilmaydi."""

    sync_capable = True
    async_capable = True

    def __init__(self, get_response: Callable[[HttpRequest], Any]) -> None:
        self.get_response = get_response
        self._is_async = iscoroutinefunction(get_response)
        if self._is_async:
            markcoroutinefunction(self)

    def __call__(self, request: HttpRequest) -> Any:
        if self._is_async:
            return self.__acall__(request)
        blocked = _blocked_response(request, getattr(request, "user", None))
        return blocked if blocked is not None else self.get_response(request)

    async def __acall__(self, request: HttpRequest) -> HttpResponse:
        auser = getattr(request, "auser", None)
        user = await auser() if auser is not None else None
        blocked = _blocked_response(request, user)
        return blocked if blocked is not None else await self.get_response(request)


def _blocked_response(request: HttpRequest, user: Any) -> HttpResponse | None:
    if (
        user is not None
        and user.is_authenticated
        and getattr(user, "must_change_password", False)
        and request.path not in ALLOWED_PATHS
    ):
        if request.path.startswith("/admin/"):
            # Admin sahifasi: JSON emas — parol almashtirish sahifasiga yo'naltiriladi.
            return redirect("admin:password_change")
        return JsonResponse(
            {"detail": _("Avval parolni almashtiring."), "code": "password_change_required"},
            status=403,
        )
    return None
