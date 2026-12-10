"""GRD-05 (#306): 90+ ball tasdiqlanganda sertifikat avtomatik yaratiladi (PDF, QR).

Yaratish — `FinalGrade` saqlanganda (har qanday yo'l: API, admin), idempotent: qayta tasdiqlashda
takror yaratilmaydi, raqam o'zgarmaydi. Sertifikat FIO, kurs va o'qituvchi nomini berilgan paytdagi
holatida saqlaydi. Talaba faqat o'z sertifikatlarini ko'radi va yuklab oladi (begona raqam — 404).
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.test import APIClient

from apps.certificates import pdf
from apps.certificates.models import Certificate
from apps.grading.models import FinalGrade
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db

LIST_URL = "/api/me/certificates"


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _confirm(lab: Membership, score: str) -> None:
    url = f"/api/sections/{lab.section_id}/students/{lab.student_id}/score"
    res = _client(lab.section.instructor).put(
        url, {"score": score, "reason": "Yakuniy suhbat natijasi"}, format="json"
    )
    assert res.status_code == 200, res.content


def _pdf_url(number: str) -> str:
    return f"/api/me/certificates/{number}.pdf"


def test_grd_05_certificate_created_on_confirmed_90_plus() -> None:
    lab = _approved()
    lab.student.full_name = "Qoʻchqorov Gʻayrat Ўктамович"
    lab.student.save(update_fields=["full_name"])
    _confirm(lab, "95.50")
    cert = Certificate.objects.get(student=lab.student, course=lab.section.course)
    assert cert.score == Decimal("95.50")
    assert re.fullmatch(r"MLAB-\d{4}-[0-9A-HJKMNP-TV-Z]{8}", cert.number)
    assert len(cert.token) >= 22
    assert cert.full_name == "Qoʻchqorov Gʻayrat Ўктамович"
    assert cert.course_title == lab.section.course.title
    assert cert.instructor_name == lab.section.instructor.full_name
    assert cert.revoked_at is None


@pytest.mark.parametrize("score", ["89.99", "50.00"])
def test_grd_05_no_certificate_below_90(score: str) -> None:
    lab = _approved()
    _confirm(lab, score)
    assert not Certificate.objects.exists()


def test_grd_05_reconfirmation_is_idempotent() -> None:
    lab = _approved()
    _confirm(lab, "91.00")
    first = Certificate.objects.get()
    lab.student.full_name = "Yangi Ism"
    lab.student.save(update_fields=["full_name"])
    _confirm(lab, "97.00")
    _confirm(lab, "92.00")
    cert = Certificate.objects.get()
    assert (cert.pk, cert.number, cert.token) == (first.pk, first.number, first.token)
    assert cert.score == Decimal("91.00")  # berilgan hujjat o'zgarmaydi
    assert cert.full_name == first.full_name


def test_grd_05_admin_path_also_issues_certificate() -> None:
    """Signal — `FinalGrade` qaysi yo'l bilan saqlansa ham (API, admin, shell)."""
    lab = _approved()
    FinalGrade.objects.create(
        student=lab.student,
        course=lab.section.course,
        section=lab.section,
        recommended_score=Decimal("90.00"),
        confirmed_score=Decimal("90.00"),
        confirmed_by=lab.section.instructor,
    )
    assert Certificate.objects.filter(student=lab.student).count() == 1


def test_grd_05_db_constraints() -> None:
    lab = _approved()
    _confirm(lab, "93.00")
    cert = Certificate.objects.get()
    with pytest.raises(IntegrityError), transaction.atomic():
        Certificate.objects.filter(pk=cert.pk).update(score=Decimal("89.00"))
    with pytest.raises(IntegrityError), transaction.atomic():
        Certificate.objects.create(
            student=cert.student,
            course=cert.course,
            section=cert.section,
            number="MLAB-2026-ZZZZZZZZ",
            token="t" * 22,
            score=Decimal("95.00"),
            full_name="x",
            course_title="x",
            instructor_name="x",
        )
    with pytest.raises(IntegrityError), transaction.atomic():
        Certificate.objects.filter(pk=cert.pk).update(revoke_reason="sabab")  # vaqtsiz bekor


def test_grd_05_student_lists_and_downloads_own_certificate() -> None:
    lab = _approved()
    _confirm(lab, "96.00")
    cert = Certificate.objects.get()
    client = _client(lab.student)
    res = client.get(LIST_URL)
    assert res.status_code == 200
    items = res.json()
    assert datetime.fromisoformat(items[0].pop("issued_at")) == cert.issued_at
    assert items == [
        {
            "number": cert.number,
            "course": cert.course_title,
            "score": "96.00",
            "revoked": False,
            "pdf_url": _pdf_url(cert.number),
            "verify_url": f"http://testserver/verify/{cert.token}",
        }
    ]
    res = client.get(_pdf_url(cert.number))
    assert res.status_code == 200
    assert res["Content-Type"] == "application/pdf"
    assert res["Content-Disposition"] == f'attachment; filename="sertifikat-{cert.number}.pdf"'
    assert res["Cache-Control"] == "no-store"
    body = res.content
    assert body.startswith(b"%PDF-")
    assert b"NotoSans" in body  # unicode shrift ulangan (Helvetica emas)


def test_grd_05_pdf_date_is_local_tashkent_day() -> None:
    """Sana Toshkent vaqtida: UTC 20:00 — mahalliy ertasi kun (oldin test kechqurun yiqilardi)."""
    lab = _approved()
    _confirm(lab, "90.00")
    cert = Certificate.objects.get()
    cert.issued_at = datetime(2026, 12, 10, 20, 0, tzinfo=UTC)
    assert "Berilgan sana: 11.12.2026" in pdf.lines(cert)


def test_grd_05_pdf_lines_contain_required_fields() -> None:
    """SRS GRD-05: FIO, kurs, o'qituvchi, kafedra, universitet, platforma, ball, sana, raqam."""
    lab = _approved()
    lab.student.full_name = "Gʻulomova Oʻgʻiloy"
    lab.student.save(update_fields=["full_name"])
    _confirm(lab, "90.00")
    cert = Certificate.objects.get()
    text = "\n".join(pdf.lines(cert))
    for part in (
        "Gʻulomova Oʻgʻiloy",
        cert.course_title,
        cert.instructor_name,
        "Kompyuter ilmlari va sunʼiy intellekt texnologiyalari kafedrasi",
        "Abu Rayhon Beruniy nomidagi Urganch davlat universiteti",
        "MLab",
        timezone.localtime(cert.issued_at).strftime("%d.%m.%Y"),
        cert.number,
    ):
        assert part in text, part
    assert cert.student.hemis_id not in text  # Hemis ID sertifikatda yo'q
    assert "90.00" not in text  # #521: jami ball sertifikatda ko'rsatilmaydi
    assert "ball" not in text


def test_grd_05_qr_points_to_verify_page() -> None:
    lab = _approved()
    _confirm(lab, "99.00")
    cert = Certificate.objects.get()
    assert pdf.verify_path(cert) == f"/verify/{cert.token}"


def test_grd_05_idor_other_student_certificate_is_404() -> None:
    lab = _approved()
    _confirm(lab, "94.00")
    cert = Certificate.objects.get()
    stranger = make_user()
    assert _client(stranger).get(LIST_URL).json() == []
    assert _client(stranger).get(_pdf_url(cert.number)).status_code == 404
    assert _client(lab.student).get(_pdf_url("MLAB-2026-AAAAAAAA")).status_code == 404
    # O'qituvchi /api/me/... orqali talaba sertifikatini ololmaydi
    assert _client(lab.section.instructor).get(_pdf_url(cert.number)).status_code in (403, 404)
    assert APIClient().get(LIST_URL).status_code in (401, 403)
    assert APIClient().get(_pdf_url(cert.number)).status_code in (401, 403)


def test_grd_05_revoked_certificate_is_not_downloadable() -> None:
    lab = _approved()
    _confirm(lab, "94.00")
    cert = Certificate.objects.get()
    Certificate.objects.filter(pk=cert.pk).update(
        revoked_at=timezone.now(), revoke_reason="Halollik buzilishi"
    )
    client = _client(lab.student)
    assert client.get(LIST_URL).json()[0]["revoked"] is True
    assert client.get(_pdf_url(cert.number)).status_code == 404


def test_grd_05_long_name_still_renders() -> None:
    lab = _approved()
    lab.student.full_name = "Abdurahmonov " * 12
    lab.student.save(update_fields=["full_name"])
    _confirm(lab, "100.00")
    cert = Certificate.objects.get()
    assert pdf.render(cert, "https://example.test/verify/x").startswith(b"%PDF-")


def test_515_certificate_pdf_draws_platform_logo(monkeypatch: pytest.MonkeyPatch) -> None:
    """Egasining 2026-12-08 qarori: universitet logotipi emas — MLab logotipi."""
    lab = _approved()
    _confirm(lab, "95.00")
    cert = Certificate.objects.get()
    calls: list[float] = []
    original = pdf.draw_logo

    def spy(c: Any, x: float, y: float, size: float) -> None:
        calls.append(size)
        original(c, x, y, size)

    monkeypatch.setattr(pdf, "draw_logo", spy)
    assert pdf.render(cert, "https://example.test/verify/x").startswith(b"%PDF-")
    assert len(calls) == 1
    assert calls[0] > 0


def test_515_logo_geometry_matches_frontend_favicon() -> None:
    """Sayt (favicon) va sertifikatdagi logotip bir xil: tugunlar, chiziq va ranglar."""
    svg = (Path(settings.BASE_DIR).parent / "frontend" / "public" / "favicon.svg").read_text()
    path = "M{} {} V{} L{} {} L{} {} V{}".format(
        *pdf.LOGO_PATH[0],
        pdf.LOGO_PATH[1][1],
        *pdf.LOGO_PATH[2],
        *pdf.LOGO_PATH[3],
        pdf.LOGO_PATH[4][1],
    )
    assert f'd="{path}"' in svg
    for cx, cy in (*pdf.LOGO_NODES, pdf.LOGO_HUB):
        assert f'cx="{cx}" cy="{cy}"' in svg
    assert pdf.LOGO_PRIMARY in svg
    assert pdf.LOGO_ACCENT in svg


def test_521_both_logos_and_serif_font_in_pdf(monkeypatch: pytest.MonkeyPatch) -> None:
    """Egasining qarori: chapda universitet, o'ngda MLab logotipi; sarlavha serif shriftda."""
    lab = _approved()
    _confirm(lab, "95.00")
    cert = Certificate.objects.get()
    drawn: list[bool] = []
    original = pdf.draw_university_logo

    def spy(c: Any, x: float, y: float, size: float) -> bool:
        result = original(c, x, y, size)
        drawn.append(result)
        return result

    monkeypatch.setattr(pdf, "draw_university_logo", spy)
    body = pdf.render(cert, "https://example.test/verify/x")
    assert drawn == [True]  # fayl repoda bor
    assert b"NotoSerif" in body
    assert b"/Subtype /Image" in body


def test_521_missing_university_logo_does_not_break_pdf(monkeypatch: pytest.MonkeyPatch) -> None:
    lab = _approved()
    _confirm(lab, "95.00")
    cert = Certificate.objects.get()
    monkeypatch.setattr(pdf, "UNIVERSITY_LOGO", Path("/nonexistent/logo.png"))
    assert pdf.render(cert, "https://example.test/verify/x").startswith(b"%PDF-")
