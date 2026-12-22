"""NFR-08 (#631): `authed_user(request) -> User` tiplangan yordamchi testi."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory
from rest_framework.authentication import BasicAuthentication
from rest_framework.exceptions import NotAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from apps.accounts.models import Role
from apps.accounts.permissions import authed_user
from tests.accounts.factories import make_user

pytestmark = pytest.mark.django_db


def _drf_request(user: Any) -> Request:
    http_request = RequestFactory().get("/api/test")
    drf_request = Request(http_request)
    drf_request.user = user
    return drf_request


def test_nfr_08_authed_user_returns_authenticated_user_from_http_request() -> None:
    user = make_user(role=Role.STUDENT)
    request = RequestFactory().get("/admin/")
    request.user = user
    assert authed_user(request) is user


def test_nfr_08_authed_user_returns_authenticated_user_from_drf_request() -> None:
    user = make_user(role=Role.INSTRUCTOR, direction=None)
    request = _drf_request(user)
    assert authed_user(request) is user


def test_nfr_08_authed_user_rejects_anonymous_user() -> None:
    request = _drf_request(AnonymousUser())
    with pytest.raises(NotAuthenticated) as exc_info:
        authed_user(request)
    assert exc_info.value.status_code == 401


def test_nfr_08_authed_user_rejects_inactive_user() -> None:
    inactive = make_user(role=Role.STUDENT, is_active=False)
    request = _drf_request(inactive)
    with pytest.raises(NotAuthenticated) as exc_info:
        authed_user(request)
    assert exc_info.value.status_code == 401


def test_nfr_08_authed_user_rejects_non_user_and_unauthenticated_object() -> None:
    fake_authed = SimpleNamespace(is_authenticated=True, is_active=True)
    for bad in (None, fake_authed, object()):
        request = _drf_request(bad)
        with pytest.raises(NotAuthenticated) as exc_info:
            authed_user(request)
        assert exc_info.value.status_code == 401


def test_nfr_08_authed_user_in_drf_view_returns_401_for_anonymous_and_200_for_user() -> None:
    class ProbeView(APIView):
        # BasicAuthentication WWW-Authenticate beradi -> DRF NotAuthenticated'ni 401 qaytaradi.
        authentication_classes = (BasicAuthentication,)
        permission_classes = ()

        def get(self, request: Request) -> Response:
            user = authed_user(request)
            return Response({"id": user.pk})

    factory = APIRequestFactory()

    anon_req = factory.get("/probe")
    anon_resp = ProbeView.as_view()(anon_req)
    assert anon_resp.status_code == 401
    assert anon_resp.data["code"] == "not_authenticated"

    student = make_user(role=Role.STUDENT)
    authed_req = factory.get("/probe")
    force_authenticate(authed_req, user=student)
    authed_resp = ProbeView.as_view()(authed_req)
    assert authed_resp.status_code == 200
    assert authed_resp.data == {"id": student.pk}
