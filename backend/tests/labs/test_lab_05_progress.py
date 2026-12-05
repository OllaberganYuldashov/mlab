"""LAB-05, AGR-05, MON-01 (#352): laboratoriyalar progressi API testlari (N+1 va IDOR)."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.courses.models import Course, Topic
from apps.grading.models import (
    Assignment,
    Level,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Understanding,
    Variant,
)
from apps.labs.models import LabWork
from apps.sections.models import Membership, MembershipStatus, Section
from tests.accounts.factories import make_user
from tests.sections.factories import make_course, make_instructor, make_membership, make_section

pytestmark = pytest.mark.django_db

ME_URL = "/api/me/labs/progress"


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _approve(section: Section, student: User) -> Membership:
    m = make_membership(section=section, student=student)
    m.status = MembershipStatus.APPROVED
    m.decided_at = max(timezone.now(), m.requested_at)
    m.decided_by = section.instructor
    m.save()
    return m


def _setup_assignment(course: Course, num: int) -> tuple[Topic, Assignment, Variant]:
    code = f"M{num:02d}"
    acode = f"A{num:02d}"
    topic = Topic.objects.create(course=course, code=code, title=f"Mavzu {num}", order=num)
    assignment = Assignment.objects.create(
        course=course, code=acode, title=f"Topshiriq {num}", topic_code=code, statement="shart"
    )
    variant = Variant.objects.create(assignment=assignment, level=Level.BASIC, number=1, params={})
    return topic, assignment, variant


def _submit(
    student: User,
    assignment: Assignment,
    variant: Variant,
    score: int,
    policy: SubmissionPolicy = SubmissionPolicy.ON_TIME,
) -> Submission:
    sa, _ = StudentAssignment.objects.get_or_create(
        student=student,
        assignment=assignment,
        defaults={"variant": variant, "level": Level.BASIC, "seed": 1},
    )
    return Submission.objects.create(
        student_assignment=sa,
        code="x = 1",
        status=SubmissionStatus.DONE,
        score=score,
        final_score=Decimal(score),
        result={"steps": []},
        policy=policy,
        finished_at=timezone.now() + timedelta(seconds=1),
    )


def test_lab_05_student_progress_statuses_and_no_n_plus_1(
    django_assert_max_num_queries: object,
) -> None:
    course = make_course()
    section = make_section(course=course)
    student = make_user()
    other = make_user()
    _approve(section, student)
    _approve(section, other)

    # 5 ta topshiriq: A01=100 (completed), A02=70 (submitted), A03=LabWork (in_progress),
    # A04=faqat practice submission (not_started), A05=boshlanmagan (other bajargan — IDOR!)
    t1, a1, v1 = _setup_assignment(course, 1)
    _, a2, v2 = _setup_assignment(course, 2)
    t3, _, _ = _setup_assignment(course, 3)
    _, a4, v4 = _setup_assignment(course, 4)
    _, a5, v5 = _setup_assignment(course, 5)

    _submit(student, a1, v1, 100)
    _submit(student, a2, v2, 70)
    LabWork.objects.create(
        student=student, section=section, topic=t3, notebook={"format": 1, "cells": []}
    )
    _submit(student, a4, v4, 100, policy=SubmissionPolicy.PRACTICE)
    # Boshqa talaba A05 ni 100 ballga bajargan — studentga ta'sir qilmasligi kerak (IDOR)
    _submit(other, a5, v5, 100)
    LabWork.objects.create(
        student=other, section=section, topic=t1, notebook={"format": 1, "cells": []}
    )

    client = _client(student)
    with django_assert_max_num_queries(5):  # type: ignore[operator]
        response = client.get(ME_URL)

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 5
    assert body["completed"] == 1
    assert body["submitted"] == 2
    assert body["percent"] == 20
    by_code = {item["assignment_code"]: item for item in body["items"]}
    assert by_code["A01"]["status"] == "completed"
    assert by_code["A01"]["best_score"] == "100.00"
    assert by_code["A02"]["status"] == "submitted"
    assert by_code["A02"]["best_score"] == "70.00"
    assert by_code["A03"]["status"] == "in_progress"
    assert by_code["A04"]["status"] == "not_started"
    assert by_code["A05"]["status"] == "not_started"


def test_lab_05_progress_permissions_and_idor() -> None:
    course = make_course()
    section = make_section(course=course)
    student = make_user()
    _approve(section, student)
    _, a1, v1 = _setup_assignment(course, 1)
    _submit(student, a1, v1, 100)

    # Tasdiqlanmagan talaba, o'qituvchi, anonim — 403/401
    assert _client(make_user()).get(ME_URL).status_code == 403
    assert _client(section.instructor).get(ME_URL).status_code == 403
    assert APIClient().get(ME_URL).status_code in (401, 403)

    # O'qituvchi o'z guruhi progressini ko'radi; begona o'qituvchi — 404; talaba — 403
    sec_url = f"/api/sections/{section.pk}/labs/progress"
    own = _client(section.instructor).get(sec_url)
    assert own.status_code == 200
    assert own.json()["total"] == 1
    assert own.json()["students"][0]["completed"] == 1
    assert own.json()["students"][0]["percent"] == 100

    stranger_instructor = make_instructor()
    assert _client(stranger_instructor).get(sec_url).status_code == 404
    assert _client(student).get(sec_url).status_code == 403


def test_lab_05_progress_ignores_incomplete_and_pending_understanding() -> None:
    """#421: QUEUED/RUNNING/FAILED va understanding=PENDING urinishlar rasmiy ballga kirmaydi."""
    course = make_course()
    section = make_section(course=course)
    student = make_user()
    _approve(section, student)

    _, a1, v1 = _setup_assignment(course, 1)
    _, a2, v2 = _setup_assignment(course, 2)
    _, a3, v3 = _setup_assignment(course, 3)

    # A01: faqat QUEUED (final_score=None) — hali topshirilgan/tugallangan hisoblanmaydi.
    sa1 = StudentAssignment.objects.create(
        student=student, assignment=a1, variant=v1, level=Level.BASIC, seed=1
    )
    Submission.objects.create(
        student_assignment=sa1,
        code="x = 1",
        status=SubmissionStatus.QUEUED,
        policy=SubmissionPolicy.ON_TIME,
    )

    # A02: DONE 100 ball, lekin understanding=PENDING — hali rasmiy emas (INT-02).
    sa2 = StudentAssignment.objects.create(
        student=student, assignment=a2, variant=v2, level=Level.BASIC, seed=1
    )
    Submission.objects.create(
        student_assignment=sa2,
        code="x = 1",
        status=SubmissionStatus.DONE,
        score=100,
        final_score=Decimal("100"),
        result={"steps": []},
        policy=SubmissionPolicy.ON_TIME,
        understanding=Understanding.PENDING,
        finished_at=timezone.now() + timedelta(seconds=1),
    )

    # A03: eski 70 ball (rasmiy) + yangi 100 ball (understanding=PENDING) -> 70 ball va submitted.
    _submit(student, a3, v3, 70)
    sa3 = StudentAssignment.objects.get(student=student, assignment=a3)
    Submission.objects.create(
        student_assignment=sa3,
        code="x = 2",
        status=SubmissionStatus.DONE,
        score=100,
        final_score=Decimal("100"),
        result={"steps": []},
        policy=SubmissionPolicy.ON_TIME,
        understanding=Understanding.PENDING,
        finished_at=timezone.now() + timedelta(seconds=2),
    )

    me_body = _client(student).get(ME_URL).json()
    by_code = {item["assignment_code"]: item for item in me_body["items"]}
    assert me_body["completed"] == 0
    assert me_body["submitted"] == 1
    assert by_code["A01"] == {
        **by_code["A01"],
        "status": "not_started",
        "best_score": None,
    }
    assert by_code["A02"] == {
        **by_code["A02"],
        "status": "not_started",
        "best_score": None,
    }
    assert by_code["A03"] == {
        **by_code["A03"],
        "status": "submitted",
        "best_score": "70.00",
    }

    sec_body = _client(section.instructor).get(f"/api/sections/{section.pk}/labs/progress").json()
    assert sec_body["students"][0]["completed"] == 0
    assert sec_body["students"][0]["submitted"] == 1
