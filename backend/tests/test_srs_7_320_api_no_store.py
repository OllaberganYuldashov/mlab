"""SRS 7 (#320): shaxsiy API javoblari umumiy kompyuterning brauzer keshida saqlanmaydi."""

from __future__ import annotations

from typing import Any

import pytest
from asgiref.sync import async_to_sync
from django.http import HttpRequest, HttpResponse
from django.test import AsyncClient, RequestFactory
from rest_framework.test import APIClient

from config.middleware import ApiNoStoreMiddleware
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("path", ["score", "certificates", "progress", "data", "membership"])
def test_srs_7_student_personal_responses_are_no_store(path: str) -> None:
    response = _client(_approved().student).get(f"/api/me/{path}")
    assert response.status_code == 200
    assert response["Cache-Control"] == "no-store"


def test_srs_7_instructor_card_and_gradebook_are_no_store() -> None:
    lab = _approved()
    client = _client(lab.section.instructor)
    base = f"/api/sections/{lab.section_id}"
    for path in (
        "gradebook",
        f"students/{lab.student_id}/score",
        f"students/{lab.student_id}/card",
    ):
        response = client.get(f"{base}/{path}")
        assert response.status_code == 200, path
        assert response["Cache-Control"] == "no-store", path


def test_srs_7_errors_are_no_store_and_other_paths_untouched() -> None:
    assert APIClient().get("/api/me/score")["Cache-Control"] == "no-store"
    response = ApiNoStoreMiddleware(lambda request: HttpResponse("ok"))(
        RequestFactory().get("/admin/")
    )
    assert "Cache-Control" not in response


def test_srs_7_view_header_wins() -> None:
    def view(request: HttpRequest) -> HttpResponse:
        return HttpResponse("ok", headers={"Cache-Control": "private, max-age=300"})

    response = ApiNoStoreMiddleware(view)(RequestFactory().get("/api/datasets/iris/file"))
    assert response["Cache-Control"] == "private, max-age=300"


def test_srs_7_async_path() -> None:
    client = AsyncClient()
    client.force_login(_approved().student)
    response: Any = async_to_sync(client.get)("/api/me/score")
    assert (response.status_code, response["Cache-Control"]) == (200, "no-store")
