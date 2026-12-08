"""RPT-02 (I5-11, #310): guruh va talaba hisobotlari PDF formatida (ReportLab, Noto Sans).

Ma'lumot manbai RPT-01 (`apps.reports.tables`) bilan bir xil. Ruxsatlar va tezlik cheklovi
Excel eksporti bilan bir xil: faqat o'z guruhi yoki admin, begona guruh/talaba — 404, talaba — 403.
Foydalanuvchi matnidagi o'zbek lotin (`oʻ`, `gʻ`), kirill va XML belgilari (`<`, `&`) xavfsiz
chiqariladi.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.reports import pdf, tables
from tests.accounts.factories import make_user
from tests.reports.test_rpt_01_excel_reports import _client, _student, _submit, group  # noqa: F401
from tests.sections.factories import make_instructor, make_section

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean() -> Any:
    cache.clear()
    yield
    cache.clear()


def test_rpt_02_group_pdf_download(group: dict[str, Any]) -> None:  # noqa: F811
    section = group["section"]
    # O'zbek lotin (U+02BB), kirill va ReportLab Paragraph XML belgilari (<, &, >) bilan sinov.
    _student(section, "Qoʻchqorov Gʻayrat Ўктамович <b&x>")
    res = _client(section.instructor).get(f"/api/sections/{section.pk}/reports/group.pdf")
    assert res.status_code == 200
    assert res["Content-Type"] == pdf.PDF_TYPE
    assert res["Content-Disposition"] == f'attachment; filename="guruh-{section.pk}.pdf"'
    assert res["Cache-Control"] == "no-store"
    assert res.content.startswith(b"%PDF-")
    assert b"%%EOF" in res.content[-64:]
    assert len(res.content) > 1000


def test_rpt_02_student_pdf_download(group: dict[str, Any]) -> None:  # noqa: F811
    section, ali = group["section"], group["ali"]
    ali.full_name = "Gʻaniyeva Oʻgʻiloy <test & Co>"
    ali.save(update_fields=["full_name"])
    url = f"/api/sections/{section.pk}/students/{ali.pk}/report.pdf"
    res = _client(section.instructor).get(url)
    assert res.status_code == 200
    assert res["Content-Type"] == pdf.PDF_TYPE
    assert res["Content-Disposition"] == (
        f'attachment; filename="talaba-{section.pk}-{ali.pk}.pdf"'
    )
    assert res["Cache-Control"] == "no-store"
    assert res.content.startswith(b"%PDF-")
    assert b"%%EOF" in res.content[-64:]


def test_rpt_02_wide_and_empty_tables_render_cleanly() -> None:
    cols = ["FIO", *[f"A{i:02d}" for i in range(1, 17)], "Topshirilgan"]
    row: list[tables.Value] = ["Aliyev Ali", *[Decimal("85.50") for _ in range(16)], "16/16"]
    wide = tables.Table("Topshiriqlar", cols, [row])
    empty = tables.Table("Testlar", ["Mavzu", "Ball"], [])
    data = pdf.render_tables("Guruh hisoboti: ML-01", [wide, empty])
    assert data.startswith(b"%PDF-")
    assert b"%%EOF" in data[-64:]


def test_rpt_02_pdf_idor(group: dict[str, Any]) -> None:  # noqa: F811
    section, ali = group["section"], group["ali"]
    group_url = f"/api/sections/{section.pk}/reports/group.pdf"
    student_url = f"/api/sections/{section.pk}/students/{ali.pk}/report.pdf"

    foreign = _client(make_instructor())
    assert foreign.get(group_url).status_code == 404
    assert foreign.get(student_url).status_code == 404

    student = _client(ali)
    assert student.get(group_url).status_code == 403
    assert student.get(student_url).status_code == 403

    assert APIClient().get(group_url).status_code in (401, 403)
    assert APIClient().get(student_url).status_code in (401, 403)

    other = make_section(instructor=section.instructor, course=section.course)
    stranger = _student(other, "Begona")
    own = _client(section.instructor)
    assert (
        own.get(f"/api/sections/{section.pk}/students/{stranger.pk}/report.pdf").status_code == 404
    )

    admin = make_user(role=Role.ADMIN, direction=None)
    assert _client(admin).get(group_url).status_code == 200
    assert _client(admin).get(student_url).status_code == 200


def test_rpt_02_pdf_exports_are_throttled(group: dict[str, Any], settings: Any) -> None:  # noqa: F811
    settings.GRADEBOOK_EXPORT_RATE = "1/min"
    section = group["section"]
    client = _client(section.instructor)
    assert client.get(f"/api/sections/{section.pk}/reports/group.pdf").status_code == 200
    assert client.get(f"/api/sections/{section.pk}/reports/group.pdf").status_code == 429


def test_rpt_02_pdf_query_count_constant(
    group: dict[str, Any],  # noqa: F811
    django_assert_max_num_queries: Any,
) -> None:
    section = group["section"]
    for i in range(6):
        _submit(_student(section, f"Talaba {i}"), group["a1"], "75.00")
    with django_assert_max_num_queries(25):
        res = _client(section.instructor).get(f"/api/sections/{section.pk}/reports/group.pdf")
    assert res.status_code == 200
