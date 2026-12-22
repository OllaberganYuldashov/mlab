"""Reports testlari uchun umumiy fixture'lar (RPT-01, RPT-02, NFR-08)."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.utils import timezone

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
from apps.sections.models import AccessWindow, MembershipStatus, WindowMode
from tests.accounts.factories import make_user
from tests.sections.factories import make_membership, make_section


@pytest.fixture
def group() -> dict[str, Any]:
    """Hisobot testlari uchun bitta guruh: 2 talaba, 1 topshiriq, 1 urinish va 1 test."""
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
    variant = Variant.objects.create(assignment=a1, level=Level.BASIC, number=1, params={})

    ali = make_user(full_name="Aliyev Ali")
    make_membership(section=section, student=ali, status=MembershipStatus.APPROVED)
    vali = make_user(full_name="=CMD()")  # formula injection urinishi
    make_membership(section=section, student=vali, status=MembershipStatus.APPROVED)

    record = StudentAssignment.objects.create(
        student=ali, assignment=a1, variant=variant, level=Level.BASIC, seed=1
    )
    Submission.objects.create(
        student_assignment=record,
        code="x",
        status=SubmissionStatus.DONE,
        score=80,
        final_score=Decimal("80.00"),
        result={"status": "ok", "tests": []},
        started_at=now,
        finished_at=now,
        policy=SubmissionPolicy.ON_TIME,
    )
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
