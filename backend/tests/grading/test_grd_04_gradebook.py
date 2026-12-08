"""GRD-04 (I5-05, #304): baholash jurnali API va Excel eksport.

Guruh x topshiriqlar: katak — rasmiy eng yuqori ball (`final.py` qoidasi), holat (`graded`,
`pending`, `missing`) va kechikish; filtrlar (mavzu, holat), sahifalash, N+1 yo'q, IDOR (begona
o'qituvchi, talaba), Excel'da formula injection yo'q.
"""

from __future__ import annotations

import io
import zipfile
from decimal import Decimal
from typing import Any

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.grading.models import (
    Assignment,
    AssignmentStep,
    FinalGrade,
    Level,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Understanding,
    Variant,
    WorkKind,
)
from apps.sections.models import MembershipStatus, Section
from tests.accounts.factories import make_user
from tests.sections.factories import make_instructor, make_membership, make_section

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean() -> Any:
    cache.clear()
    yield
    cache.clear()


def _assignment(
    section: Section, code: str, topic: str, *, independent: bool = False
) -> Assignment:
    assignment = Assignment.objects.create(
        course=section.course, code=code, title=f"Topshiriq {code}", topic_code=topic, statement="s"
    )
    Variant.objects.create(assignment=assignment, level=Level.BASIC, number=1, params={})
    if independent:
        AssignmentStep.objects.create(
            assignment=assignment,
            kind=WorkKind.INDEPENDENT,
            key="ind",
            order=1,
            title="M",
            points=100,
        )
    return assignment


def _student(section: Section, name: str) -> User:
    student = make_user(full_name=name)
    make_membership(section=section, student=student, status=MembershipStatus.APPROVED)
    return student


def _submit(
    student: User,
    assignment: Assignment,
    score: str | None,
    *,
    policy: str = SubmissionPolicy.ON_TIME,
    status: str = SubmissionStatus.DONE,
    kind: str = WorkKind.LAB,
    understanding: str = Understanding.NONE,
) -> None:
    record = StudentAssignment.objects.get_or_create(
        student=student,
        assignment=assignment,
        defaults={"variant": assignment.variants.first(), "level": Level.BASIC, "seed": 1},
    )[0]
    now = timezone.now()
    done = status == SubmissionStatus.DONE
    Submission.objects.create(
        student_assignment=record,
        kind=kind,
        code="x",
        status=status,
        score=int(Decimal(score)) if done and score else None,
        final_score=Decimal(score) if done and score else None,
        result={"status": "ok", "tests": []} if done else None,
        started_at=now if done else None,
        finished_at=now if done else None,
        policy=policy,
        understanding=understanding,
    )


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _url(section: Section, suffix: str = "") -> str:
    return f"/api/sections/{section.pk}/gradebook{suffix}"


@pytest.fixture
def book() -> dict[str, Any]:
    section = make_section()
    a1 = _assignment(section, "A01", "M01")
    a2 = _assignment(section, "A02", "M02", independent=True)
    ali = _student(section, "Aliyev Ali")
    vali = _student(section, "Valiyev Vali")
    _submit(ali, a1, "60.00", policy=SubmissionPolicy.ON_TIME)
    _submit(ali, a1, "90.00", policy=SubmissionPolicy.LATE)  # eng yuqori — kechikkan
    _submit(ali, a1, "100.00", policy=SubmissionPolicy.PRACTICE)  # mashq — hisobga kirmaydi
    _submit(ali, a2, "70.00", kind=WorkKind.INDEPENDENT)
    _submit(vali, a1, None, status=SubmissionStatus.QUEUED)
    _submit(vali, a2, "80.00", understanding=Understanding.PENDING)
    return {"section": section, "a": (a1, a2), "ali": ali, "vali": vali}


def test_grd_04_gradebook_columns_cells_and_scores(book: dict[str, Any]) -> None:
    section = book["section"]
    res = _client(section.instructor).get(_url(section))
    assert res.status_code == 200
    body = res.json()
    assert [c["key"] for c in body["columns"]] == ["A01", "A02", "A02:independent"]
    assert body["columns"][2]["kind"] == "independent"
    assert body["count"] == 2
    ali, vali = body["results"]
    assert ali["student"]["full_name"] == "Aliyev Ali"
    assert ali["cells"]["A01"] == {"score": "90.00", "status": "graded", "late": True}
    assert ali["cells"]["A02"] == {"score": None, "status": "missing", "late": False}
    assert ali["cells"]["A02:independent"]["score"] == "70.00"
    assert vali["cells"]["A01"]["status"] == "pending"
    assert vali["cells"]["A02"]["status"] == "pending"  # tushunish savoliga javob kutilmoqda
    assert set(ali["components"]) == {"practical", "independent", "knowledge", "activity"}
    assert ali["total"] == ali["recommended"]
    assert ali["confirmed"] is False


def test_grd_04_filters_topic_and_status(book: dict[str, Any]) -> None:
    section = book["section"]
    client = _client(section.instructor)
    body = client.get(_url(section), {"topic": "M01"}).json()
    assert [c["key"] for c in body["columns"]] == ["A01"]
    assert list(body["results"][0]["cells"]) == ["A01"]

    pending = client.get(_url(section), {"status": "pending"}).json()
    assert [r["student"]["full_name"] for r in pending["results"]] == ["Valiyev Vali"]
    missing = client.get(_url(section), {"status": "missing", "topic": "M01"}).json()
    assert missing["count"] == 0

    FinalGrade.objects.create(
        course=section.course,
        section=section,
        student=book["ali"],
        confirmed_score=Decimal("50.00"),
        recommended_score=Decimal("50.00"),
        confirmed_by=section.instructor,
    )
    confirmed = client.get(_url(section), {"status": "confirmed"}).json()
    assert [r["student"]["full_name"] for r in confirmed["results"]] == ["Aliyev Ali"]
    assert confirmed["results"][0]["total"] == "50.00"
    unconfirmed = client.get(_url(section), {"status": "unconfirmed"}).json()
    assert [r["student"]["full_name"] for r in unconfirmed["results"]] == ["Valiyev Vali"]


@pytest.mark.parametrize(
    "params", [{"topic": "X1"}, {"status": "bad"}, {"page_size": 0}, {"page_size": 101}]
)
def test_grd_04_invalid_filters_400(book: dict[str, Any], params: dict[str, Any]) -> None:
    section = book["section"]
    assert _client(section.instructor).get(_url(section), params).status_code == 400


def test_grd_04_pagination(book: dict[str, Any]) -> None:
    section = book["section"]
    client = _client(section.instructor)
    first = client.get(_url(section), {"page_size": 1}).json()
    second = client.get(_url(section), {"page_size": 1, "page": 2}).json()
    assert first["num_pages"] == 2
    assert first["results"][0]["student"]["full_name"] == "Aliyev Ali"
    assert second["results"][0]["student"]["full_name"] == "Valiyev Vali"
    assert client.get(_url(section), {"page_size": 1, "page": 3}).status_code == 404


def test_grd_04_no_n_plus_1(book: dict[str, Any], django_assert_max_num_queries: Any) -> None:
    section = book["section"]
    a1, a2 = book["a"]
    for i in range(10):
        student = _student(section, f"Talaba {i:02d}")
        _submit(student, a1, f"{i * 10}.00")
        _submit(student, a2, "50.00", kind=WorkKind.INDEPENDENT)
    client = _client(section.instructor)
    # auth/sessiya + guruh + ustunlar(2) + a'zolar + kataklar + yakuniy natija (4 + faollik 6)
    with django_assert_max_num_queries(18):
        res = client.get(_url(section))
    assert res.json()["count"] == 12


def test_grd_04_idor_foreign_instructor_and_student(book: dict[str, Any]) -> None:
    section = book["section"]
    for user in (make_instructor(), book["ali"]):
        client = _client(user)
        expected = 404 if user.role == Role.INSTRUCTOR else 403
        assert client.get(_url(section)).status_code == expected
        assert client.get(_url(section, ".xlsx")).status_code == expected
    assert APIClient().get(_url(section)).status_code in (401, 403)
    admin = make_user(role=Role.ADMIN, direction=None)
    assert _client(admin).get(_url(section)).status_code == 200


def test_grd_04_other_section_members_not_included(book: dict[str, Any]) -> None:
    section = book["section"]
    other = make_section(instructor=section.instructor, course=section.course)
    _student(other, "Begona Talaba")
    names = [
        r["student"]["full_name"]
        for r in _client(section.instructor).get(_url(section)).json()["results"]
    ]
    assert "Begona Talaba" not in names


def test_grd_04_xlsx_export_and_no_formula_injection(book: dict[str, Any]) -> None:
    section = book["section"]
    _student(section, "=HYPERLINK(1)")
    res = _client(section.instructor).get(_url(section, ".xlsx"), {"topic": "M01"})
    assert res.status_code == 200
    assert res["Content-Type"].startswith("application/vnd.openxmlformats")
    assert res["Content-Disposition"] == f'attachment; filename="jurnal-{section.pk}.xlsx"'
    assert res["Cache-Control"] == "no-store"
    with zipfile.ZipFile(io.BytesIO(res.content)) as xlsx:
        sheet = xlsx.read("xl/worksheets/sheet1.xml").decode()
        strings = xlsx.read("xl/sharedStrings.xml").decode()
    assert "<f>" not in sheet
    assert "=HYPERLINK(1)" in strings
    assert "Aliyev Ali" in strings
    assert "Valiyev Vali" in strings
    assert "A01" in strings
    assert "A02" not in strings  # mavzu filtri
    assert "<v>90</v>" in sheet  # Ali A01 kechikkan eng yuqori ball


def test_grd_04_xlsx_is_throttled(book: dict[str, Any], settings: Any) -> None:
    settings.GRADEBOOK_EXPORT_RATE = "1/min"
    section = book["section"]
    client = _client(section.instructor)
    assert client.get(_url(section, ".xlsx")).status_code == 200
    assert client.get(_url(section, ".xlsx")).status_code == 429
    assert client.get(_url(section)).status_code == 200  # JSON jurnal cheklanmaydi
