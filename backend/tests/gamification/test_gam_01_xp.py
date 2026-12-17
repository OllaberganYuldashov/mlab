"""GAM-01 (#576; ADR-0013): XP — server tasdiqlagan hodisalardan, bir marta, kunlik chegara bilan.

- Ma'ruza, test, laboratoriya (birinchi rasmiy, ball oshishi), mustaqil — bitta tranzaksiyada.
- Bir hodisa ikki marta → bitta XP; kunlik chegaradan keyin XP qo'shilmaydi (Asia/Tashkent kuni).
- Preview (AGR-10), mashq va javob kutayotgan urinish XP bermaydi; XP yakuniy ballni o'zgartirmaydi.
- `GET /api/me/xp`; `manage.py backfill_xp` idempotent; ledger append-only.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from datetime import datetime, timedelta
from decimal import Decimal
from io import StringIO
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from django.db import DatabaseError, IntegrityError, transaction
from django.utils import timezone

from apps.courses import quiz
from apps.courses.models import Lecture, LectureProgress, LectureStep, Question, QuizAttempt, Topic
from apps.gamification import service
from apps.gamification.models import XpEvent, XpKind
from apps.grading import final
from apps.grading import service as grading
from apps.grading.models import (
    Assignment,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Understanding,
    WorkKind,
)
from apps.grading.sandbox import fake
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.grading.test_agr_02_submit_api import _post, membership  # noqa: F401
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401  (fixture)
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor

pytestmark = pytest.mark.django_db

ME = "/api/me/xp"
TASHKENT = ZoneInfo("Asia/Tashkent")


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.responses.clear()
    fake.calls.clear()
    yield
    cache.clear()


def _xp(student_id: int, kind: str | None = None) -> list[tuple[str, int, int, int]]:
    rows = XpEvent.objects.filter(student_id=student_id).order_by("pk")
    if kind is not None:
        rows = rows.filter(kind=kind)
    return list(rows.values_list("kind", "source_id", "points", "amount"))


def _total(student_id: int) -> int:
    return service.summary(student_id).total


def _half() -> dict[str, object]:
    tests = [
        {"step": "load", "kind": "visible", "name": "v", "passed": True, "message": ""},
        {"step": "load", "kind": "hidden", "name": "a", "passed": True, "message": ""},
        {"step": "clean", "kind": "hidden", "name": "b", "passed": False, "message": ""},
    ]
    return {"status": "ok", "error": None, "stdout": "", "tests": tests}


# --- Ma'ruza --------------------------------------------------------------------------------


def _lecture(topic: Topic, steps: int = 2) -> None:
    lecture = Lecture.objects.create(topic=topic, title="Ma'ruza")
    for i in range(1, steps + 1):
        LectureStep.objects.create(lecture=lecture, order=i, title=f"Q{i}", body="matn")


def test_gam_01_lecture_completion_gives_xp_once() -> None:
    member = _approved()
    topic = Topic.objects.get(code="M01")
    _lecture(topic)
    client = _client(member.student)
    url = "/api/course/topics/M01/lecture/progress"
    client.post(url, {"step": 1}, format="json")
    assert _xp(member.student.pk) == []  # hali oxirgi qadam emas
    for _ in range(3):  # takror va orqaga qaytish — bitta hodisa
        client.post(url, {"step": 2}, format="json")
        client.post(url, {"step": 1}, format="json")
    assert _xp(member.student.pk) == [(XpKind.LECTURE_COMPLETED, topic.pk, 10, 10)]


# --- Test -----------------------------------------------------------------------------------


def _quiz_topic(member: Membership, questions: int = 10) -> Topic:
    topic = Topic.objects.get(code="M01")
    for i in range(questions):
        Question.objects.create(
            topic=topic,
            key=f"{i:064x}",
            text="Savol?",
            options=["a", "b"],
            answer=0,
            position=i + 1,
        )
    course = member.section.course
    course.quiz_questions, course.quiz_attempts = questions, 3
    course.save(update_fields=["quiz_questions", "quiz_attempts"])
    return topic


def _solve(member: Membership, correct: int) -> QuizAttempt:
    client = _client(member.student)
    attempt_id = client.post("/api/course/topics/M01/quiz/attempts").json()["id"]
    attempt = QuizAttempt.objects.get(pk=attempt_id)
    answers: dict[str, int] = {}
    for item in attempt.items.select_related("question").order_by("position"):
        right = item.order.index(item.asked()["answer"])
        answers[str(item.position)] = right if len(answers) < correct else 1 - right
    response = client.post(
        f"/api/course/quiz/attempts/{attempt_id}/submit", {"answers": answers}, format="json"
    )
    assert response.status_code == 200
    return QuizAttempt.objects.get(pk=attempt_id)


def test_gam_01_quiz_first_submit_and_improvement_only() -> None:
    member = _approved()
    topic = _quiz_topic(member)
    first = _solve(member, correct=6)  # 60% → 6
    assert _xp(member.student.pk) == [
        (XpKind.QUIZ_SUBMITTED, topic.pk, 10, 10),
        (XpKind.QUIZ_SCORE, first.pk, 6, 6),
    ]
    _solve(member, correct=4)  # pastroq — XP yo'q, kamaymaydi ham
    third = _solve(member, correct=9)  # 90% → yana 3
    assert _xp(member.student.pk, XpKind.QUIZ_SCORE) == [
        (XpKind.QUIZ_SCORE, first.pk, 6, 6),
        (XpKind.QUIZ_SCORE, third.pk, 3, 3),
    ]
    assert _total(member.student.pk) == 19


def test_gam_01_expired_quiz_finalized_by_worker_gives_xp() -> None:
    member = _approved()
    topic = _quiz_topic(member)
    attempt_id = _client(member.student).post("/api/course/topics/M01/quiz/attempts").json()["id"]
    QuizAttempt.objects.filter(pk=attempt_id).update(deadline=timezone.now() - timedelta(hours=1))
    assert quiz.finalize_expired() == 1
    assert _xp(member.student.pk) == [(XpKind.QUIZ_SUBMITTED, topic.pk, 10, 10)]  # 0 ball


def test_gam_01_preview_quiz_gives_no_xp() -> None:
    member = _approved()
    _quiz_topic(member)
    instructor = member.section.instructor
    client = _client(instructor)
    base = f"/api/sections/{member.section_id}/preview"
    attempt_id = client.post(f"{base}/topics/M01/quiz/attempts").json()["id"]
    response = client.post(
        f"{base}/quiz/attempts/{attempt_id}/submit", {"answers": {}}, format="json"
    )
    assert response.status_code == 200
    assert QuizAttempt.objects.get(pk=attempt_id).submitted_at is not None
    assert not XpEvent.objects.exists()


# --- Laboratoriya va mustaqil ---------------------------------------------------------------


def test_gam_01_lab_first_official_and_score_increase(membership: Membership) -> None:  # noqa: F811
    student = membership.student.pk
    fake.responses.append(_half())
    first = _post(membership).json()["id"]
    grading.grade(first)  # 40 ball
    assignment = Assignment.objects.get().pk
    assert _xp(student) == [
        (XpKind.LAB_SUBMITTED, assignment, 20, 20),
        (XpKind.LAB_SCORE, first, 8, 8),
    ]
    fake.responses.append(_half())
    grading.grade(_post(membership).json()["id"])  # yana 40 — oshmadi
    best = _post(membership).json()["id"]
    grading.grade(best)  # 100
    assert _xp(student, XpKind.LAB_SCORE)[-1] == (XpKind.LAB_SCORE, best, 12, 12)
    assert _total(student) == 40  # 20 + 20 (maksimum)
    grading.grade(best)  # takroriy yetkazish (Celery) — o'zgarish yo'q
    assert _total(student) == 40


@pytest.mark.parametrize("policy", [SubmissionPolicy.PRACTICE])
def test_gam_01_practice_submission_gives_no_xp(
    membership: Membership,  # noqa: F811
    policy: str,
) -> None:
    sid = _post(membership).json()["id"]
    Submission.objects.filter(pk=sid).update(policy=policy)
    grading.grade(sid)
    assert Submission.objects.get(pk=sid).status == SubmissionStatus.DONE
    assert not XpEvent.objects.exists()


def test_gam_01_late_submission_counts(membership: Membership) -> None:  # noqa: F811
    sid = _post(membership).json()["id"]
    Submission.objects.filter(pk=sid).update(policy=SubmissionPolicy.LATE)
    grading.grade(sid)
    assert _total(membership.student.pk) > 0


def _record(student: Any, assignment: Assignment, **fields: Any) -> StudentAssignment:
    return StudentAssignment.objects.create(
        student=student,
        assignment=assignment,
        variant=assignment.variants.get(level="basic", number=1),
        level="basic",
        seed=1,
        **fields,
    )


def _done(record: StudentAssignment, score: str, **fields: Any) -> Submission:
    now = timezone.now()
    values: dict[str, Any] = {
        "code": "x",
        "status": SubmissionStatus.DONE,
        "score": int(Decimal(score)),
        "final_score": Decimal(score),
        "result": {"status": "ok", "tests": []},
        "started_at": now,
        "finished_at": now,
    }
    values.update(fields)
    return Submission.objects.create(student_assignment=record, **values)


def test_gam_01_pending_understanding_waits_for_answer(membership: Membership) -> None:  # noqa: F811
    assignment = Assignment.objects.get()
    record = _record(membership.student, assignment)
    sub = _done(
        record,
        "100",
        understanding=Understanding.PENDING,
        questions=[0, 1],
        question_snapshot=[
            {"text": "a", "options": ["x", "y"], "answer": 0},
            {"text": "b", "options": ["x", "y"], "answer": 0},
        ],
    )
    service.award_submission(sub.pk, timezone.now())
    assert not XpEvent.objects.exists()
    grading.answer(sub.pk, membership.student.pk, [0, 1])  # biri noto'g'ri — 50 ball
    assert _xp(membership.student.pk) == [
        (XpKind.LAB_SUBMITTED, assignment.pk, 20, 20),
        (XpKind.LAB_SCORE, sub.pk, 10, 10),
    ]


def test_gam_01_independent_once(membership: Membership) -> None:  # noqa: F811
    assignment = Assignment.objects.get()
    record = _record(membership.student, assignment)
    first = _done(record, "50", kind=WorkKind.INDEPENDENT)
    service.award_submission(first.pk, timezone.now())
    second = _done(record, "100", kind=WorkKind.INDEPENDENT)
    service.award_submission(second.pk, timezone.now())
    assert _xp(membership.student.pk) == [
        (XpKind.INDEPENDENT_SUBMITTED, assignment.pk, 15, 15),
    ]


def test_gam_01_lab_preview_gives_no_xp(membership: Membership) -> None:  # noqa: F811
    instructor = membership.section.instructor
    url = f"/api/sections/{membership.section_id}/preview/labs/M01/submissions"
    sid = _client(instructor).post(url, {"code": "df = 1"}, format="json").json()["id"]
    grading.grade(sid)
    assert Submission.objects.get(pk=sid).status == SubmissionStatus.DONE
    assert not XpEvent.objects.exists()


# --- Kunlik chegara (Asia/Tashkent) ---------------------------------------------------------


def _topics(n: int) -> list[Topic]:
    course = _approved().section.course
    return [
        Topic.objects.get_or_create(
            course=course, code=f"T{i:02d}", defaults={"title": "T", "order": 100 + i}
        )[0]
        for i in range(n)
    ]


def test_gam_01_daily_cap_then_next_tashkent_day() -> None:
    student = make_user()
    topics = _topics(17)
    day1 = datetime(2026, 12, 17, 23, 30, tzinfo=TASHKENT)  # 18:30 UTC
    for topic in topics[:15]:
        service.award_lecture(student.pk, topic.pk, day1)
    assert service.summary(student.pk, day1).today == service.DAILY_CAP == 150
    service.award_lecture(student.pk, topics[15].pk, day1 + timedelta(minutes=10))
    capped = XpEvent.objects.get(source_id=topics[15].pk)
    assert (capped.points, capped.amount) == (10, 0)  # qayd etildi, XP qo'shilmadi
    assert _total(student.pk) == 150
    # 00:30 Toshkent (UTC bo'yicha hali 17-dekabr) — yangi kun.
    day2 = day1 + timedelta(hours=1)
    assert day2.astimezone(ZoneInfo("UTC")).date() == day1.date()
    service.award_lecture(student.pk, topics[16].pk, day2)
    assert XpEvent.objects.get(source_id=topics[16].pk).amount == 10
    # Chegara tufayli yo'qolgan XP keyin qayta hisoblanmaydi.
    service.award_lecture(student.pk, topics[15].pk, day2)
    assert _total(student.pk) == 160
    summary = service.summary(student.pk, day2)
    assert (summary.today, summary.remaining_today) == (10, 140)


def test_gam_01_partial_amount_at_cap() -> None:
    student = make_user()
    topics = _topics(16)
    at = timezone.now()
    for topic in topics[:14]:
        service.award_lecture(student.pk, topic.pk, at)  # 140
    QuizAttempt.objects.create(
        student=student,
        topic=topics[14],
        number=1,
        deadline=at,
        submitted_at=at,
        score=10,
        max_score=10,
    )
    service.award_quiz(QuizAttempt.objects.get(student=student), at)
    assert _xp(student.pk)[-2:] == [
        (XpKind.QUIZ_SUBMITTED, topics[14].pk, 10, 10),
        (XpKind.QUIZ_SCORE, QuizAttempt.objects.get().pk, 10, 0),
    ]


# --- Ledger, rasmiy baho va API -------------------------------------------------------------


def test_gam_01_ledger_is_append_only_and_unique() -> None:
    student = make_user()
    topic = _topics(1)[0]
    service.award_lecture(student.pk, topic.pk, timezone.now())
    event = XpEvent.objects.get()
    with pytest.raises(DatabaseError), transaction.atomic():
        XpEvent.objects.filter(pk=event.pk).update(amount=0)
    with pytest.raises(DatabaseError), transaction.atomic():
        XpEvent.objects.filter(pk=event.pk).delete()
    with pytest.raises(IntegrityError), transaction.atomic():
        XpEvent.objects.create(
            student=student,
            kind=XpKind.LECTURE_COMPLETED,
            source_id=topic.pk,
            points=10,
            amount=10,
            day=event.day,
        )
    with pytest.raises(IntegrityError), transaction.atomic():
        XpEvent.objects.create(
            student=student, kind="bogus", source_id=1, points=1, amount=1, day=event.day
        )
    with pytest.raises(IntegrityError), transaction.atomic():
        XpEvent.objects.create(
            student=student,
            kind=XpKind.QUIZ_SCORE,
            source_id=1,
            points=1,
            amount=2,
            day=event.day,
        )


def test_gam_01_xp_does_not_change_final_score(membership: Membership) -> None:  # noqa: F811
    grading.grade(_post(membership).json()["id"])
    course = membership.section.course
    before = final.compute(membership.student, course)
    assert XpEvent.objects.exists()
    for topic in Topic.objects.filter(course=course):  # qo'shimcha XP — ball baribir o'sha
        service.award_lecture(membership.student.pk, topic.pk, timezone.now())
    assert _total(membership.student.pk) > 40
    assert final.compute(membership.student, course) == before


def test_gam_01_official_grade_modules_do_not_read_xp() -> None:
    root = Path(settings.BASE_DIR) / "apps" / "grading"
    for name in ("final.py", "gradebook.py", "results.py"):
        tree = ast.parse((root / name).read_text(encoding="utf-8"))
        imported = {
            node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
        } | {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        assert not any("gamification" in module for module in imported), name


def test_gam_01_me_xp_api_and_access() -> None:
    member = _approved()
    topic = Topic.objects.get(code="M01")
    service.award_lecture(member.student.pk, topic.pk, timezone.now())
    other = make_user()
    service.award_lecture(other.pk, topic.pk, timezone.now())  # begona XP aralashmaydi
    response = _client(member.student).get(ME)
    assert response.status_code == 200
    body = response.json()  # GAM-02/03 (#577) daraja va nishon maydonlarini qo'shdi
    assert {k: body[k] for k in ("total", "today", "daily_cap", "remaining_today")} == {
        "total": 10,
        "today": 10,
        "daily_cap": 150,
        "remaining_today": 140,
    }
    assert _client(make_instructor()).get(ME).status_code == 403
    assert _client(member.section.instructor).post(ME).status_code in (403, 405)
    assert _client(member.student).post(ME, {"total": 999}).status_code == 405
    from rest_framework.test import APIClient

    assert APIClient().get(ME).status_code in (401, 403)


# --- backfill_xp ----------------------------------------------------------------------------


def test_gam_01_backfill_is_idempotent_and_chronological(membership: Membership) -> None:  # noqa: F811
    student = membership.student
    topic = Topic.objects.get(code="M01")
    assignment = Assignment.objects.get()
    past = timezone.now() - timedelta(days=3)
    LectureProgress.objects.create(student=student, topic=topic, max_step=2, completed_at=past)
    QuizAttempt.objects.create(
        student=student,
        topic=topic,
        number=1,
        deadline=past,
        submitted_at=past,
        score=5,
        max_score=10,
    )
    record = _record(student, assignment)
    first = _done(record, "40", finished_at=past)
    second = _done(record, "100", finished_at=past + timedelta(days=1))
    _done(record, "100", policy=SubmissionPolicy.PRACTICE)  # mashq — XP yo'q
    assert not XpEvent.objects.exists()  # ORM bilan yaratilgan tarix — XP hali yo'q
    out = StringIO()
    call_command("backfill_xp", stdout=out)
    assert "6 ta yangi" in out.getvalue()
    assert sorted(_xp(student.pk)) == sorted(
        [
            (XpKind.LECTURE_COMPLETED, topic.pk, 10, 10),
            (XpKind.QUIZ_SUBMITTED, topic.pk, 10, 10),
            (XpKind.QUIZ_SCORE, QuizAttempt.objects.get().pk, 5, 5),
            (XpKind.LAB_SUBMITTED, assignment.pk, 20, 20),
            (XpKind.LAB_SCORE, first.pk, 8, 8),
            (XpKind.LAB_SCORE, second.pk, 12, 12),
        ]
    )
    assert XpEvent.objects.get(source_id=second.pk, kind=XpKind.LAB_SCORE).day == service.xp_day(
        past + timedelta(days=1)
    )
    call_command("backfill_xp", stdout=StringIO())
    assert XpEvent.objects.count() == 6


def test_gam_01_xp_failure_never_loses_the_grade(
    membership: Membership,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def broken(*args: Any, **kwargs: Any) -> None:
        raise DatabaseError("xp jadvali yo'q")

    monkeypatch.setattr(service, "award_submission", broken)
    sid = _post(membership).json()["id"]
    assert grading.grade(sid) == "done"
    assert Submission.objects.get(pk=sid).status == SubmissionStatus.DONE
    assert any(r.message == "xp.award_failed" for r in caplog.records)
    monkeypatch.undo()
    call_command("backfill_xp", stdout=StringIO())  # tiklash
    assert _total(membership.student.pk) == 40
