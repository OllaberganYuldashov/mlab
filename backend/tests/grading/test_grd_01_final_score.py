"""GRD-01 (I5-02, #301): 100 ballik yakuniy natija — kurs vaznlari bilan bitta joyda hisoblanadi.

Vaznlar kurs darajasida (default: Amaliy 35, Mustaqil 25, Bilim 20, Jamoaviy 10, Faollik 10). R1'da
jamoaviy topshiriq yo'q — uning bali amaliyga qo'shiladi (45). Manbalar: amaliy — topshiriqlarning
rasmiy eng yuqori bali (AGR-06), bilim — mavzu testlarining eng yaxshi urinishi; mustaqil (manba
hali yo'q) — 0 va `available: false`; faollik — `test_grd_02_activity.py`.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.core.cache import cache
from django.db import IntegrityError
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.courses.content import ContentError, _parse_defaults
from apps.courses.models import Course, Question, QuizAttempt, Topic
from apps.grading import final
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
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor, make_membership

pytestmark = pytest.mark.django_db

D = Decimal


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


# --- Yordamchilar ----------------------------------------------------------------------------


def _assignment(course: Course, code: str) -> Assignment:
    assignment = Assignment.objects.create(
        course=course, code=code, title=code, topic_code="M01", statement="s"
    )
    Variant.objects.create(assignment=assignment, level=Level.BASIC, number=1, params={})
    return assignment


def _record(student: User, assignment: Assignment) -> StudentAssignment:
    return StudentAssignment.objects.get_or_create(
        student=student,
        assignment=assignment,
        defaults={"variant": assignment.variants.first(), "level": Level.BASIC, "seed": 1},
    )[0]


def _done(
    student: User,
    assignment: Assignment,
    final_score: str,
    *,
    policy: str = SubmissionPolicy.ON_TIME,
    understanding: str = Understanding.NONE,
) -> None:
    now = timezone.now()
    Submission.objects.create(
        student_assignment=_record(student, assignment),
        code="x",
        status=SubmissionStatus.DONE,
        score=int(D(final_score)),
        final_score=D(final_score),
        result={"status": "ok", "tests": []},
        started_at=now,
        finished_at=now,
        policy=policy,
        understanding=understanding,
    )


def _quiz_topic(course: Course, code: str, order: int) -> Topic:
    topic, _ = Topic.objects.get_or_create(
        course=course, code=code, defaults={"title": code, "order": order}
    )
    Question.objects.create(
        topic=topic,
        key=f"{order:064x}",
        text="Savol?",
        options=["a", "b"],
        answer=0,
        position=1,
    )
    return topic


def _quiz(student: User, topic: Topic, score: int | None, total: int = 10, number: int = 1) -> None:
    now = timezone.now()
    QuizAttempt.objects.create(
        student=student,
        topic=topic,
        number=number,
        deadline=now + timedelta(minutes=15),
        submitted_at=now if score is not None else None,
        score=score,
        max_score=total,
    )


def _by_key(result: final.FinalScore) -> dict[str, final.Component]:
    return {c.key: c for c in result.components}


# --- Vaznlar (kurs darajasida) ---------------------------------------------------------------


def test_grd_01_default_weights_and_r1_team_moves_to_practical() -> None:
    lab = _approved()
    result = final.compute(lab.student, lab.section.course)
    comps = _by_key(result)
    assert [c.key for c in result.components] == [
        "practical",
        "independent",
        "knowledge",
        "activity",
    ]
    assert {k: c.weight for k, c in comps.items()} == {
        "practical": 45,  # 35 + jamoaviy 10 (R1)
        "independent": 25,
        "knowledge": 20,
        "activity": 10,
    }
    assert sum(c.weight for c in result.components) == 100
    assert result.total == D("0.00")
    assert not comps["independent"].available
    # GRD-02 (#302): oyna ochilgan — faollik hisoblanadi, talaba hali faol emas.
    assert comps["activity"].available
    assert comps["activity"].points == D("0.00")


def test_grd_01_weights_must_sum_to_100_in_db() -> None:
    course = _approved().section.course
    course.weight_practical = 50
    with pytest.raises(IntegrityError):
        course.save(update_fields=["weight_practical"])


def test_grd_01_course_yaml_weights_validated() -> None:
    weights = {
        "weight_practical": 40,
        "weight_independent": 20,
        "weight_knowledge": 20,
        "weight_team": 10,
        "weight_activity": 10,
    }
    assert _parse_defaults(weights, 1) == weights
    with pytest.raises(ContentError, match="100"):
        _parse_defaults({**weights, "weight_practical": 41}, 1)
    with pytest.raises(ContentError):
        _parse_defaults({"weight_practical": -1}, 1)
    # Faqat bittasi berilsa — qolganlari default bilan yig'indi tekshiriladi
    with pytest.raises(ContentError, match="100"):
        _parse_defaults({"weight_knowledge": 30}, 1)


def test_grd_01_custom_course_weights_are_used() -> None:
    lab = _approved()
    course = lab.section.course
    Course.objects.filter(pk=course.pk).update(
        weight_practical=50, weight_independent=10, weight_knowledge=30, weight_team=0
    )
    course.refresh_from_db()
    comps = _by_key(final.compute(lab.student, course))
    assert (comps["practical"].weight, comps["knowledge"].weight) == (50, 30)


# --- Amaliy (topshiriqlar) -------------------------------------------------------------------


def test_grd_01_practical_is_mean_of_best_official_scores_over_all_assignments() -> None:
    lab = _approved()
    course, student = lab.section.course, lab.student
    a1, a2 = _assignment(course, "A01"), _assignment(course, "A02")
    _assignment(course, "A03")  # topshirilmagan — 0
    _done(student, a1, "60.00")
    _done(student, a1, "90.00")  # eng yuqori
    _done(student, a2, "100.00", policy=SubmissionPolicy.PRACTICE)  # mashq — hisobga kirmaydi
    _done(student, a2, "30.00", policy=SubmissionPolicy.LATE)  # kechikkan — jarimadan keyingi ball
    _done(student, a2, "100.00", understanding=Understanding.PENDING)  # INT-02: hali rasmiy emas
    practical = _by_key(final.compute(student, course))["practical"]
    assert practical.percent == D("40.00")  # (90 + 30 + 0) / 3
    assert practical.points == D("18.00")  # 45 * 40%
    assert practical.available


def test_grd_01_other_students_and_courses_do_not_leak() -> None:
    lab = _approved()
    course = lab.section.course
    a1 = _assignment(course, "A01")
    other = make_user()
    _done(other, a1, "100.00")
    assert _by_key(final.compute(lab.student, course))["practical"].percent == D("0.00")


# --- Bilim (mavzu testlari) ------------------------------------------------------------------


def test_grd_01_knowledge_is_mean_of_best_quiz_attempt_over_quiz_topics() -> None:
    lab = _approved()
    course, student = lab.section.course, lab.student
    m01 = _quiz_topic(course, "M01", 1)
    m02 = _quiz_topic(course, "M02", 2)
    _quiz_topic(course, "M03", 3)  # urinish yo'q — 0
    Topic.objects.create(course=course, code="M04", title="bank yo'q", order=4)  # hisobga kirmaydi
    _quiz(student, m01, 5)
    _quiz(student, m01, 8, number=2)  # 80%
    _quiz(student, m02, 9, total=12, number=1)  # 75%
    _quiz(student, m02, None, number=2)  # topshirilmagan — hisobga kirmaydi
    knowledge = _by_key(final.compute(student, course))["knowledge"]
    assert knowledge.percent == D("51.67")  # (80 + 75 + 0) / 3 = 51.666…
    assert knowledge.points == D("10.33")  # 20 * 51.666…% = 10.333…
    assert knowledge.available


def test_grd_01_total_is_sum_of_rounded_component_points() -> None:
    lab = _approved()
    course, student = lab.section.course, lab.student
    a1 = _assignment(course, "A01")
    _done(student, a1, "100.00")
    m01 = _quiz_topic(course, "M01", 1)
    _quiz(student, m01, 10)
    result = final.compute(student, course)
    # 45 + 20 + faollik 10 (oyna ochiqligida topshirdi va shu haftada faol); mustaqil hali 0.
    assert result.total == D("75.00")
    assert result.total == sum(c.points for c in result.components)


def test_grd_01_empty_course_has_no_available_sources() -> None:
    lab = _approved()
    comps = _by_key(final.compute(lab.student, lab.section.course))
    assert not comps["practical"].available
    assert not comps["knowledge"].available
    assert comps["practical"].points == D("0.00")


def test_grd_01_compute_many_matches_single_and_query_count_is_constant(
    django_assert_max_num_queries: Any,
) -> None:
    lab = _approved()
    course = lab.section.course
    a1 = _assignment(course, "A01")
    m01 = _quiz_topic(course, "M01", 1)
    students = [make_user() for _ in range(5)]
    for i, student in enumerate(students):
        _done(student, a1, f"{i * 20}.00")
        _quiz(student, m01, i * 2)
    with django_assert_max_num_queries(10):  # 4 + faollik (GRD-02) 6
        many = final.compute_many(course, [s.pk for s in students])
    for student in students:
        assert many[student.pk] == final.compute(student, course)


# --- API: talaba va o'qituvchi ---------------------------------------------------------------


def test_grd_01_student_sees_own_score() -> None:
    lab = _approved()
    a1 = _assignment(lab.section.course, "A01")
    _done(lab.student, a1, "50.00")
    response = _client(lab.student).get("/api/me/score")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == "32.50"  # amaliy 22.50 + faollik 10 (GRD-02: oynada topshirdi)
    assert body["max"] == 100
    assert body["components"][0] == {
        "key": "practical",
        "weight": 45,
        "percent": "50.00",
        "points": "22.50",
        "available": True,
    }


def test_grd_01_student_without_group_gets_403() -> None:
    assert _client(make_user()).get("/api/me/score").status_code == 403


def _url(membership: Membership, student_id: int | None = None) -> str:
    student = student_id or membership.student_id
    return f"/api/sections/{membership.section_id}/students/{student}/score"


def test_grd_01_instructor_sees_own_students_score() -> None:
    lab = _approved()
    response = _client(lab.section.instructor).get(_url(lab))
    assert response.status_code == 200
    assert response.json()["total"] == "0.00"
    admin = make_user(role=Role.ADMIN, direction=None)
    assert _client(admin).get(_url(lab)).status_code == 200


def test_grd_01_idor_foreign_instructor_student_and_non_member() -> None:
    lab = _approved()
    url = _url(lab)
    assert _client(make_instructor()).get(url).status_code == 404  # begona o'qituvchi
    assert _client(lab.student).get(url).status_code == 403  # talaba — o'qituvchi endpoint'i emas
    other = _approved()
    # O'z guruhi ID'si bilan boshqa guruh talabasi — 404
    assert _client(lab.section.instructor).get(_url(lab, other.student_id)).status_code == 404
    pending = make_membership(section=lab.section, student=make_user())
    assert _client(lab.section.instructor).get(_url(lab, pending.student_id)).status_code == 404
    from rest_framework.test import APIClient

    assert APIClient().get(url).status_code in (401, 403)
