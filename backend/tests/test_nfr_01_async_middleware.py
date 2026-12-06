"""NFR-01 (#475): MIDDLEWARE zanjiri to'liq async-capable (ASGI so'rovlari navbatlanmaydi).

Django `ASGIHandler` zanjirida bitta faqat-sinxron middleware bo'lsa, undan keyingi butun zanjir
`sync_to_async(thread_sensitive=True)` ichida — parallel so'rovlar bitta thread'da (#448).
"""

from __future__ import annotations

from typing import Any

import pytest
from asgiref.sync import async_to_sync, iscoroutinefunction
from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.test import AsyncClient, RequestFactory
from django.utils.module_loading import import_string

from apps.accounts.middleware import PasswordChangeRequiredMiddleware
from apps.accounts.models import User
from config.observability import RequestIdMiddleware
from tests.accounts.factories import make_user

pytestmark = pytest.mark.django_db


def test_nfr_01_every_middleware_is_async_capable() -> None:
    for path in settings.MIDDLEWARE:
        cls = import_string(path)
        assert getattr(cls, "async_capable", False), f"{path}: async_capable emas"
        assert getattr(cls, "sync_capable", True), f"{path}: sync_capable emas (WSGI/test Client)"


async def _ok(request: HttpRequest) -> HttpResponse:
    return HttpResponse("ok")


def test_nfr_01_request_id_async_path_sets_header_and_resets_context() -> None:
    from config.observability import current_request_id

    middleware = RequestIdMiddleware(_ok)
    assert iscoroutinefunction(middleware)
    request = RequestFactory().get("/api/x", headers={"X-Request-ID": "caddy-abc.1"})
    response = async_to_sync(middleware)(request)
    assert response["X-Request-ID"] == "caddy-abc.1"
    assert current_request_id() in ("", "-", None)  # so'rovdan keyin kontekst tozalangan


def test_nfr_01_request_id_sync_path_still_sync() -> None:
    middleware = RequestIdMiddleware(lambda request: HttpResponse("ok"))
    assert not iscoroutinefunction(middleware)
    response = middleware(RequestFactory().get("/api/x"))
    assert len(response["X-Request-ID"]) == 32


def _must_change_user() -> User:
    user = make_user()
    User.objects.filter(pk=user.pk).update(must_change_password=True)
    user.refresh_from_db()
    return user


def test_nfr_01_password_change_required_enforced_on_asgi() -> None:
    client = AsyncClient()
    client.force_login(_must_change_user())
    response: Any = async_to_sync(client.get)("/api/directions")
    assert response.status_code == 403
    assert response.json()["code"] == "password_change_required"
    assert response["X-Request-ID"]
    me: Any = async_to_sync(client.get)("/api/auth/me")
    assert me.status_code == 200


def test_nfr_01_password_change_middleware_async_uses_auser() -> None:
    user = _must_change_user()

    async def auser() -> User:
        return user

    middleware = PasswordChangeRequiredMiddleware(_ok)
    assert iscoroutinefunction(middleware)
    request = RequestFactory().get("/api/directions")
    request.auser = auser
    # Sinxron `request.user` ga tegilmaydi (async kontekstda DB so'rovi taqiqlangan).
    response = async_to_sync(middleware)(request)
    assert response.status_code == 403
