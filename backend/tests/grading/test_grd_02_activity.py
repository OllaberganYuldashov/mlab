"""GRD-02 (I5-03, #302): faollik balli — qatnashish, muddatida topshirish, muntazamlik.

Formula — `apps/grading/activity.py` va `docs/learn/grading-activity.md`. Har qism alohida va birga,
boshqa guruh aralashmasligi, so'rovlar soni va 100 ballik natijaga ulanish tekshiriladi.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta
from decimal import Decimal
from fractions import Fraction
from typing import Any

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.courses.models import Course, QuizAttempt, Topic
from apps.grading import final
from apps.grading.activity import _week, activity_many
from apps.grading.models import (
    Assignment,
    Level,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Variant,
)
from apps.monitoring.models import LiveStatus
from apps.sections.models import AccessWindow, MembershipStatus, Section, WindowMode
from tests.accounts.factories import make_user
from tests.sections.factories import make_membership, make_section

pytestmark = pytest.mark.django_db

NOW = timezone.make_aware(datetime(2026, 12, 9, 12, 0))  # chorshanba
WEEK = timedelta(days=7)


def _topic(course: Course, code: str, order: int) -> Topic:
    return Topic.objects.get_or_create(
        course=course, code=code, defaults={"title": code, "order": order}
    )[0]


def _assignment(course: Course, code: str, topic_code: str) -> Assignment:
    assignment = Assignment.objects.create(
        course=course, code=code, title=code, topic_code=topic_code, statement="s"
    )
    Variant.objects.create(assignment=assignment, level=Level.BASIC, number=1, params={})
    return assignment


def _student(section: Section) -> User:
    student = make_user()
    make_membership(section=section, student=student, status=MembershipStatus.APPROVED)
    return student


def _submit(student: User, assignment: Assignment, at: datetime, policy: str) -> None:
    record = StudentAssignment.objects.get_or_create(
        student=student,
        assignment=assignment,
        defaults={"variant": assignment.variants.first(), "level": Level.BASIC, "seed": 1},
    )[0]
    Submission.objects.create(
        student_assignment=record,
        code="x",
        status=SubmissionStatus.DONE,
        score=50,
        final_score=Decimal("50"),
        result={"status": "ok", "tests": []},
        started_at=at,
        finished_at=at,
        policy=policy,
        created_at=at,
    )


def _window(section: Section, topic: Topic, opens: datetime, closes: datetime | None) -> None:
    AccessWindow.objects.create(
        section=section,
        topic=topic,
        mode=WindowMode.SCHEDULED if closes else WindowMode.OPEN_NOW,
        opens_at=opens,
        closes_at=closes,
    )


@pytest.fixture
def setup() -> dict[str, Any]:
    """3 hafta: M01 (2 hafta oldin), M02 (1 hafta oldin) oynalari tugagan, M03 — hozir ochiq."""
    section = make_section()
    course = section.course
    topics = [_topic(course, f"M0{i}", i) for i in (1, 2, 3)]
    a1 = _assignment(course, "A01", "M01")
    a2 = _assignment(course, "A02", "M02")
    a3 = _assignment(course, "A03", "M03")
    _window(section, topics[0], NOW - 2 * WEEK, NOW - 2 * WEEK + timedelta(hours=2))
    _window(section, topics[1], NOW - WEEK, NOW - WEEK + timedelta(hours=2))
    _window(section, topics[2], NOW - timedelta(hours=1), None)
    return {"section": section, "course": course, "topics": topics, "a": (a1, a2, a3)}


def test_grd_02_attendance_counts_finished_windows_and_attended_current(
    setup: dict[str, Any],
) -> None:
    section, course = setup["section"], setup["course"]
    a1, _a2, a3 = setup["a"]
    student = _student(section)
    _submit(student, a1, NOW - 2 * WEEK + timedelta(minutes=30), SubmissionPolicy.ON_TIME)
    act = activity_many(course, [student.pk], now=NOW)[student.pk]
    # M01 qatnashgan, M02 yo'q; M03 davom etmoqda va hali qatnashmagan — hisobga kirmaydi.
    assert act.attendance == Fraction(1, 2)

    _submit(student, a3, NOW - timedelta(minutes=10), SubmissionPolicy.ON_TIME)
    act = activity_many(course, [student.pk], now=NOW)[student.pk]
    assert act.attendance == Fraction(2, 3)


def test_grd_02_lab_visit_counts_as_attendance(setup: dict[str, Any]) -> None:
    section, course = setup["section"], setup["course"]
    student = _student(section)
    LiveStatus.objects.create(section=section, topic=setup["topics"][1], student=student)
    act = activity_many(course, [student.pk], now=NOW)[student.pk]
    assert act.attendance == Fraction(1, 2)


def test_grd_02_window_closed_by_instructor_still_held_if_members_submitted(
    setup: dict[str, Any],
) -> None:
    section, course = setup["section"], setup["course"]
    a1 = setup["a"][0]
    AccessWindow.objects.filter(section=section, topic=setup["topics"][0]).update(
        mode=WindowMode.CLOSED, opens_at=None, closes_at=None
    )
    present, absent = _student(section), _student(section)
    _submit(present, a1, NOW - 2 * WEEK + timedelta(minutes=30), SubmissionPolicy.ON_TIME)
    result = activity_many(course, [present.pk, absent.pk], now=NOW)
    assert result[present.pk].attendance == Fraction(1, 2)  # M01 (tarix) + M02
    assert result[absent.pk].attendance == Fraction(0, 2)


def test_grd_02_on_time_ratio_over_officially_submitted_assignments(
    setup: dict[str, Any],
) -> None:
    section, course = setup["section"], setup["course"]
    a1, a2, _a3 = setup["a"]
    student = _student(section)
    act = activity_many(course, [student.pk], now=NOW)[student.pk]
    assert act.on_time is None  # rasmiy topshiruv yo'q — qism o'rtachaga kirmaydi

    _submit(student, a1, NOW - 2 * WEEK + timedelta(minutes=30), SubmissionPolicy.LATE)
    _submit(student, a1, NOW - 2 * WEEK + timedelta(minutes=40), SubmissionPolicy.ON_TIME)
    _submit(student, a2, NOW - WEEK + timedelta(hours=3), SubmissionPolicy.LATE)
    _submit(student, a2, NOW - WEEK + timedelta(hours=30), SubmissionPolicy.PRACTICE)
    act = activity_many(course, [student.pk], now=NOW)[student.pk]
    assert act.on_time == Fraction(1, 2)


def test_grd_02_regularity_is_share_of_active_weeks(setup: dict[str, Any]) -> None:
    section, course = setup["section"], setup["course"]
    a2 = setup["a"][1]
    student = _student(section)
    # 3 hafta (2 hafta oldingi dushanbadan shu haftagacha);
    # faol: o'tgan hafta (mashq) + shu hafta (test).
    _submit(student, a2, NOW - WEEK + timedelta(days=1), SubmissionPolicy.PRACTICE)
    QuizAttempt.objects.create(
        student=student,
        topic=setup["topics"][0],
        number=1,
        started_at=NOW - timedelta(hours=2),
        deadline=NOW,
        max_score=10,
    )
    # Birinchi oynadan oldingi faollik hisobga kirmaydi.
    _submit(student, a2, NOW - 5 * WEEK, SubmissionPolicy.PRACTICE)
    act = activity_many(course, [student.pk], now=NOW)[student.pk]
    assert act.regularity == Fraction(2, 3)


def test_grd_02_ratio_is_mean_of_available_parts() -> None:
    from apps.grading.activity import Activity

    assert Activity(Fraction(1, 2), None, Fraction(1)).ratio == Fraction(3, 4)
    assert Activity(Fraction(1), Fraction(0), Fraction(1, 2)).ratio == Fraction(1, 2)
    assert Activity(None, None, None).ratio is None
    assert not Activity(None, None, None).available


def test_grd_02_unavailable_without_group_or_held_window() -> None:
    section = make_section()
    course = section.course
    member = _student(section)
    outsider = make_user()
    result = activity_many(course, [member.pk, outsider.pk], now=NOW)
    assert not result[member.pk].available
    assert not result[outsider.pk].available


def test_grd_02_other_group_does_not_leak(setup: dict[str, Any]) -> None:
    course = setup["course"]
    a1 = setup["a"][0]
    other = make_section(course=course)
    stranger = _student(other)
    _submit(stranger, a1, NOW - 2 * WEEK + timedelta(minutes=30), SubmissionPolicy.ON_TIME)
    student = _student(setup["section"])
    result = activity_many(course, [student.pk, stranger.pk], now=NOW)
    assert result[student.pk].attendance == Fraction(0, 2)
    # Begona guruhda oyna o'tkazilmagan, lekin a'zosi on_time topshirgan — shu guruh uchun tarix.
    assert result[stranger.pk].attendance == Fraction(1, 1)


def test_grd_02_query_count_is_constant(
    setup: dict[str, Any], django_assert_max_num_queries: Any
) -> None:
    section, course = setup["section"], setup["course"]
    a1, a2, _a3 = setup["a"]
    students = [_student(section) for _ in range(6)]
    for i, student in enumerate(students):
        _submit(student, a1 if i % 2 else a2, NOW - WEEK, SubmissionPolicy.ON_TIME)
        LiveStatus.objects.create(section=section, topic=setup["topics"][2], student=student)
    with django_assert_max_num_queries(6):
        result = activity_many(course, [s.pk for s in students], now=NOW)
    assert all(r.available for r in result.values())


def test_grd_02_week_starts_on_monday_in_local_time() -> None:
    sunday_night = timezone.make_aware(datetime(2026, 12, 13, 23, 30))
    monday = timezone.make_aware(datetime(2026, 12, 14, 0, 30))
    assert _week(sunday_night).isoformat() == "2026-12-07"
    assert _week(monday).isoformat() == "2026-12-14"


def test_grd_02_activity_component_in_final_score_and_api() -> None:
    now = timezone.now()
    # #637: hamma vaqt joriy haftada. Avval `now - 3h` edi: dushanba 00:00-03:00 (mahalliy) da o'tgan
    # haftaga tushib, muntazamlik 1/2 hafta (83.33%) bo'lardi.
    week_start = timezone.make_aware(datetime.combine(_week(now), time.min))
    start = max(now - timedelta(hours=3), week_start)
    step = (now - start) / 3
    section = make_section()
    course = section.course
    topic = _topic(course, "M01", 1)
    a1 = _assignment(course, "A01", "M01")
    _window(section, topic, start, start + 2 * step)
    student = _student(section)
    _submit(student, a1, start + step, SubmissionPolicy.ON_TIME)

    comps = {c.key: c for c in final.compute(student, course).components}
    activity = comps["activity"]
    assert activity.available
    assert activity.percent == Decimal("100.00")
    assert activity.points == Decimal("10.00")

    client = APIClient()
    client.force_authenticate(student)
    body = client.get("/api/me/score").json()
    row = next(c for c in body["components"] if c["key"] == "activity")
    assert row["available"] is True
    assert Decimal(str(row["points"])) == Decimal("10.00")
