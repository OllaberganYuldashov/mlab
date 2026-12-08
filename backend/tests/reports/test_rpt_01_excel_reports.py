"""RPT-01 (I5-10, #309): talaba va guruh hisobotlari Excel'da — faqat o'z guruhlari.

Guruh hisoboti: natijalar, topshiriqlar, faollik varaqlari. Talaba hisoboti: natija (komponentlar),
topshiriqlar, testlar, faollik. IDOR: begona o'qituvchi, talaba, boshqa guruh talabasi — 403/404.
"""

from __future__ import annotations

import io
import zipfile
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.courses.models import QuizAttempt, Topic
from apps.grading.models import (
    Assignment,
    Level,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Variant,
)
from apps.reports import tables
from apps.sections.models import AccessWindow, MembershipStatus, Section, WindowMode
from tests.accounts.factories import make_user
from tests.sections.factories import make_instructor, make_membership, make_section

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean() -> Any:
    cache.clear()
    yield
    cache.clear()


def _student(section: Section, name: str) -> User:
    student = make_user(full_name=name)
    make_membership(section=section, student=student, status=MembershipStatus.APPROVED)
    return student


def _submit(student: User, assignment: Assignment, score: str) -> None:
    record = StudentAssignment.objects.get_or_create(
        student=student,
        assignment=assignment,
        defaults={"variant": assignment.variants.first(), "level": Level.BASIC, "seed": 1},
    )[0]
    now = timezone.now()
    Submission.objects.create(
        student_assignment=record,
        code="x",
        status=SubmissionStatus.DONE,
        score=int(Decimal(score)),
        final_score=Decimal(score),
        result={"status": "ok", "tests": []},
        started_at=now,
        finished_at=now,
        policy=SubmissionPolicy.ON_TIME,
    )


@pytest.fixture
def group() -> dict[str, Any]:
    section = make_section(name="ML-01")
    course = section.course
    topic = Topic.objects.create(course=course, code="M01", title="Kirish", order=1)
    now = timezone.now()
    AccessWindow.objects.create(
        section=section,
        topic=topic,
        mode=WindowMode.SCHEDULED,
        opens_at=now - timedelta(hours=3),
        closes_at=now - timedelta(hours=1),
    )
    a1 = Assignment.objects.create(
        course=course, code="A01", title="Chiziqli regressiya", topic_code="M01", statement="s"
    )
    Variant.objects.create(assignment=a1, level=Level.BASIC, number=1, params={})
    ali = _student(section, "Aliyev Ali")
    vali = _student(section, "=CMD()")  # formula injection urinishi
    _submit(ali, a1, "80.00")
    QuizAttempt.objects.create(
        student=ali,
        topic=topic,
        number=1,
        deadline=now,
        submitted_at=now,
        score=7,
        max_score=10,
    )
    return {"section": section, "ali": ali, "vali": vali, "a1": a1}


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _sheets(content: bytes) -> tuple[str, str]:
    with zipfile.ZipFile(io.BytesIO(content)) as xlsx:
        sheets = "".join(
            xlsx.read(name).decode()
            for name in xlsx.namelist()
            if name.startswith("xl/worksheets/sheet")
        )
        strings = xlsx.read("xl/sharedStrings.xml").decode()
        workbook = xlsx.read("xl/workbook.xml").decode()
    return sheets + workbook, strings


def test_rpt_01_group_report_tables(group: dict[str, Any]) -> None:
    results, assignments, activity = tables.group_report(group["section"])
    assert [t.title for t in (results, assignments, activity)] == [
        "Natijalar",
        "Topshiriqlar",
        "Faollik",
    ]
    # Tartib FIO bo'yicha (DB collation'iga bog'liq) — qatorlar nom bo'yicha olinadi.
    by_name = {row[0]: row for row in results.rows}
    assert set(by_name) == {"=CMD()", "Aliyev Ali"}
    ali = by_name["Aliyev Ali"]
    assert ali[1] == group["ali"].hemis_id
    assert ali[-1] == "yo'q"  # tasdiqlanmagan
    assert assignments.header[1] == "A01"
    cells = {row[0]: list(row[1:]) for row in assignments.rows}
    assert cells["Aliyev Ali"] == [Decimal("80.00"), "1/1"]
    assert cells["=CMD()"] == ["topshirilmagan", "0/1"]
    parts = {row[0]: row[1] for row in activity.rows}
    assert parts["Aliyev Ali"] == Decimal("100.00")  # qatnashish
    assert parts["=CMD()"] == Decimal("0.00")


def test_rpt_01_student_report_tables(group: dict[str, Any]) -> None:
    report = tables.student_report(group["section"], group["ali"].pk)
    assert report is not None
    summary, assignments, quizzes, activity = report
    assert ["FIO", "Aliyev Ali", None, None] in [list(r) for r in summary.rows]
    assert ["Guruh", "ML-01", None, None] in [list(r) for r in summary.rows]
    practical = next(r for r in summary.rows if r[0] == "Amaliy")
    assert practical[1:] == [45, Decimal("80.00"), Decimal("36.00")]
    assert list(assignments.rows[0]) == [
        "A01",
        "M01",
        "Chiziqli regressiya",
        Decimal("80.00"),
        "baholangan",
        "yo'q",
    ]
    assert list(quizzes.rows[0]) == ["M01", "Kirish", 7, 10, 1]
    assert activity.rows[0][0] == Decimal("100.00")


def test_rpt_01_student_outside_section_returns_none(group: dict[str, Any]) -> None:
    other = make_section(instructor=group["section"].instructor, course=group["section"].course)
    stranger = _student(other, "Begona")
    assert tables.student_report(group["section"], stranger.pk) is None


def test_rpt_01_group_xlsx_download(group: dict[str, Any]) -> None:
    section = group["section"]
    res = _client(section.instructor).get(f"/api/sections/{section.pk}/reports/group.xlsx")
    assert res.status_code == 200
    assert res["Content-Type"] == tables.XLSX_TYPE
    assert res["Content-Disposition"] == f'attachment; filename="guruh-{section.pk}.xlsx"'
    assert res["Cache-Control"] == "no-store"
    sheets, strings = _sheets(res.content)
    assert "<f>" not in sheets  # "=CMD()" formula emas, matn
    assert "=CMD()" in strings
    for title in ("Natijalar", "Topshiriqlar", "Faollik"):
        assert f'name="{title}"' in sheets


def test_rpt_01_student_xlsx_download(group: dict[str, Any]) -> None:
    section, ali = group["section"], group["ali"]
    url = f"/api/sections/{section.pk}/students/{ali.pk}/report.xlsx"
    res = _client(section.instructor).get(url)
    assert res.status_code == 200
    assert res["Content-Disposition"] == (
        f'attachment; filename="talaba-{section.pk}-{ali.pk}.xlsx"'
    )
    sheets, strings = _sheets(res.content)
    assert "Aliyev Ali" in strings
    assert "=CMD()" not in strings  # boshqa talaba ma'lumoti yo'q
    for title in ("Natija", "Topshiriqlar", "Testlar", "Faollik"):
        assert f'name="{title}"' in sheets


def test_rpt_01_idor(group: dict[str, Any]) -> None:
    section, ali = group["section"], group["ali"]
    group_url = f"/api/sections/{section.pk}/reports/group.xlsx"
    student_url = f"/api/sections/{section.pk}/students/{ali.pk}/report.xlsx"
    foreign = _client(make_instructor())
    assert foreign.get(group_url).status_code == 404
    assert foreign.get(student_url).status_code == 404
    student = _client(ali)
    assert student.get(group_url).status_code == 403
    assert student.get(student_url).status_code == 403
    assert APIClient().get(group_url).status_code in (401, 403)
    # O'z guruhi, lekin talaba boshqa guruhda — 404.
    other = make_section(instructor=section.instructor, course=section.course)
    stranger = _student(other, "Begona")
    own = _client(section.instructor)
    assert (
        own.get(f"/api/sections/{section.pk}/students/{stranger.pk}/report.xlsx").status_code == 404
    )
    admin = make_user(role=Role.ADMIN, direction=None)
    assert _client(admin).get(group_url).status_code == 200


def test_rpt_01_exports_are_throttled(group: dict[str, Any], settings: Any) -> None:
    settings.GRADEBOOK_EXPORT_RATE = "1/min"
    section = group["section"]
    client = _client(section.instructor)
    assert client.get(f"/api/sections/{section.pk}/reports/group.xlsx").status_code == 200
    assert client.get(f"/api/sections/{section.pk}/reports/group.xlsx").status_code == 429


def test_rpt_01_group_report_query_count_constant(
    group: dict[str, Any], django_assert_max_num_queries: Any
) -> None:
    section = group["section"]
    for i in range(8):
        _submit(_student(section, f"Talaba {i}"), group["a1"], "50.00")
    with django_assert_max_num_queries(25):
        tables.group_report(section)
