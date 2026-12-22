"""SRS 10 (#320): R1 (MVP) qabul oqimi — bitta talabaning yo'li boshidan oxirigacha, haqiqiy API.

Ro'yxatdan o'tish (AUTH-01) → guruh (SEC-01..04) → kirish oynasi (ACC-02, ACC-03) → topshirish va
ball (AGR-02, AGR-05) → yakuniy ball (GRD-03) → sertifikat (GRD-05) → QR tekshiruvi (GRD-06),
hisobot (RPT-01) va "Mening ma'lumotlarim" (RPT-05). Har mijoz haqiqiy sessiya va CSRF bilan kiradi
(`force_authenticate` yo'q). Sandbox — `FakeSandbox`: talaba kodi bajarilmaydi (AGR-03).
"""

from __future__ import annotations

import secrets
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.courses.models import Topic
from apps.grading import service
from apps.grading.content import import_labs
from apps.grading.models import Submission
from apps.grading.sandbox import fake
from tests.accounts.factories import make_direction
from tests.sections.factories import make_course, make_instructor

pytestmark = pytest.mark.django_db

PASSWORD = secrets.token_urlsafe(12)
HEMIS_ID = "123456789012"
OTHER_ID = "123456789013"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.responses.clear()
    fake.calls.clear()
    yield
    cache.clear()
    fake.responses.clear()
    fake.calls.clear()


class Browser:
    """Sessiya cookie'si va CSRF tokeni bilan ishlaydigan mijoz (brauzer kabi)."""

    def __init__(self) -> None:
        self.api = APIClient(enforce_csrf_checks=True)
        self.api.get("/api/auth/csrf")

    def send(self, method: str, url: str, body: Any = None, *, expect: int) -> Any:
        token = self.api.cookies["csrftoken"].value
        response = getattr(self.api, method)(url, body, format="json", HTTP_X_CSRFTOKEN=token)
        assert response.status_code == expect, (url, response.content[:500])
        return response

    def login(self, hemis_id: str) -> None:
        self.send(
            "post", "/api/auth/login", {"hemis_id": hemis_id, "password": PASSWORD}, expect=200
        )


def _register(hemis_id: str, name: str, direction: int) -> Browser:
    browser = Browser()
    body = {
        "hemis_id": hemis_id,
        "full_name": name,
        "direction": direction,
        "password": PASSWORD,
        "consent": True,
        "policy_version": settings.PRIVACY_POLICY_VERSION,
    }
    browser.send("post", "/api/auth/register", body, expect=201)
    browser.login(hemis_id)
    return browser


def test_srs_10_mvp_flow_register_to_certificate_qr(content: Path) -> None:
    course = make_course()
    Topic.objects.create(course=course, code="M02", title="Pandas", order=1)
    import_labs(content, course)
    direction = make_direction()
    instructor = make_instructor(password=PASSWORD)
    teacher = Browser()
    teacher.login(instructor.hemis_id)

    # 1. Talaba ro'yxatdan o'tadi (rozilik bilan) va kiradi.
    student = _register(HEMIS_ID, "Oʻgʻiloy Gʻaniyeva", direction.pk)
    other = _register(OTHER_ID, "Begona Talaba", direction.pk)
    pupil = User.objects.get(hemis_id=HEMIS_ID)

    # 2. O'qituvchi guruh va havola yaratadi, talaba so'rov yuboradi, o'qituvchi tasdiqlaydi.
    section = teacher.send(
        "post",
        "/api/sections",
        {"name": "ML-21", "direction": direction.pk, "capacity": 30},
        expect=201,
    ).json()
    base = f"/api/sections/{section['id']}"
    join = teacher.send("post", f"{base}/join-token", expect=201).json()["join_path"]
    student.send("post", f"/api{join}", expect=201)
    student.send("get", "/api/labs/M02/assignment", expect=403)  # hali a'zo emas
    requests = teacher.send("get", f"{base}/members?status=pending", expect=200).json()["results"]
    ids = [row["id"] for row in requests]
    decided = teacher.send(
        "post", f"{base}/members/decide", {"ids": ids, "decision": "approve"}, expect=200
    ).json()
    assert decided["approved"] == ids

    # 3. Oyna yopiq — topshirib bo'lmaydi; "Hozir ochish" dan keyin mumkin.
    student.send("post", "/api/labs/M02/submissions", {"code": "df = 1"}, expect=403)
    teacher.send("post", f"{base}/windows/M02/open-now", {}, expect=200)
    shown = student.send("get", "/api/labs/M02/assignment", expect=200)
    assert "test_no_nan" not in shown.content.decode()  # yashirin test brauzerga bormaydi (AGR-05)

    # 4. Topshirish → baholash → natija. Begona talaba urinishni ko'rmaydi.
    sent = student.send("post", "/api/labs/M02/submissions", {"code": "df = 1"}, expect=202).json()
    assert service.grade(Submission.objects.get().pk) == "done"
    result = student.send("get", f"/api/submissions/{sent['id']}", expect=200)
    assert result.json()["final_score"] == "100.00"
    assert "test_no_nan" not in result.content.decode()
    other.send("get", f"/api/submissions/{sent['id']}", expect=404)

    # 5. Yakuniy ball: tavsiyani o'qituvchi sabab bilan 95 ga o'zgartirib tasdiqlaydi.
    before = student.send("get", "/api/me/score", expect=200).json()
    assert before["confirmed"] is None
    score_url = f"{base}/students/{pupil.pk}/score"
    student.send("put", score_url, {"score": "95.00", "reason": "o'zimga"}, expect=403)
    teacher.send("put", score_url, {"score": "95.00", "reason": "Yakuniy suhbat"}, expect=200)
    after = student.send("get", "/api/me/score", expect=200).json()
    assert (after["total"], after["confirmed"]["overridden"]) == ("95.00", True)

    # 6. Sertifikat va QR havolasi: mehmon FIO va holatni ko'radi, Hemis ID va ballni emas.
    (cert,) = student.send("get", "/api/me/certificates", expect=200).json()
    pdf = student.send("get", cert["pdf_url"], expect=200)
    assert pdf.content.startswith(b"%PDF-")
    other.send("get", cert["pdf_url"], expect=404)
    assert other.send("get", "/api/me/certificates", expect=200).json() == []
    token = cert["verify_url"].rsplit("/verify/", 1)[1]
    public = Browser().send("get", f"/api/certificates/verify/{token}", expect=200)
    assert public.json()["status"] == "valid"
    assert public.json()["full_name"] == "Oʻgʻiloy Gʻaniyeva"
    assert HEMIS_ID not in public.content.decode()
    assert "score" not in public.json()

    # 7. O'qituvchi hisoboti va talabaning "Mening ma'lumotlarim" sahifasi.
    book = teacher.send("get", f"{base}/gradebook.xlsx", expect=200)
    assert book.content.startswith(b"PK")
    student.send("get", f"{base}/gradebook.xlsx", expect=403)
    mine = student.send("get", "/api/me/data", expect=200).content.decode()
    assert HEMIS_ID in mine
    assert OTHER_ID not in mine
