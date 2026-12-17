"""Talabaning mavzular bo'yicha progressi (CNT-12, #570): ma'ruza, test, laboratoriya, mustaqil.

Har manba bitta agregat so'rov bilan olinadi — so'rovlar soni mavzular soniga bog'liq emas.
- Ma'ruza: `LectureProgress.max_step` / qadamlar soni.
- Test: topshirilgan urinishlar ichida eng yaxshi foiz (ochiq urinish hisoblanmaydi).
- Laboratoriya (mavzuda topshiriq bo'lsa): rasmiy topshirilgan (`done`, mashq emas, INT-02 javobi
  kutilmayotgan) — `submitted` va eng yuqori `final_score`; saqlangan ish bor — `in_progress`.
- Mustaqil (mavzu topshirig'ida mustaqil qadam bo'lsa): rasmiy topshirilgan — `submitted`.
- Qulflar (ACC-13, #571): guruhda qat'iy ketma-ketlik yoqilgan bo'lsa `apps.sections.sequence`
  hisobi (+6 so'rov); o'chiq — hamma ochiq, qo'shimcha so'rovsiz.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db.models import Count, Max

from apps.accounts.models import User
from apps.courses.models import LectureProgress, QuizAttempt, Topic
from apps.grading.models import (
    Assignment,
    AssignmentStep,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Understanding,
    WorkKind,
)
from apps.labs.models import LabWork
from apps.sections.models import Section
from apps.sections.sequence import OPEN, Lock, section_locks

LAB_STATUSES = ("not_started", "in_progress", "submitted")
INDEPENDENT_STATUSES = ("not_started", "submitted")


def _official(student: User, course_id: int, kind: str) -> dict[str, Decimal | None]:
    """Mavzu kodi → eng yuqori rasmiy ball (faqat topshirilganlar)."""
    rows = (
        Submission.objects.filter(
            student_assignment__student=student,
            student_assignment__assignment__course_id=course_id,
            status=SubmissionStatus.DONE,
            kind=kind,
        )
        .exclude(policy=SubmissionPolicy.PRACTICE)
        .exclude(understanding=Understanding.PENDING)
        .values("student_assignment__assignment__topic_code")
        .annotate(best=Max("final_score"))
    )
    return {r["student_assignment__assignment__topic_code"]: r["best"] for r in rows}


def _percent(score: int | None, max_score: int) -> int:
    # Topshirilgan urinishda ball doim bor (CHECK `courses_attempt_submitted_score`).
    return ((score or 0) * 100 + max_score // 2) // max_score if max_score else 0


def _lock(lock: Lock | None) -> dict[str, Any] | None:
    if lock is None:
        return None
    return {"reason": lock.reason.value, "topic": lock.blocking_code, "detail": lock.message}


def topic_progress(student: User, section: Section) -> list[dict[str, Any]]:
    """Kurs mavzulari tartibida har mavzu holati (6 ta so'rov, mavzular soniga bog'liq emas;
    qat'iy ketma-ketlik yoqilgan guruhda yana 6 ta)."""
    course_id = section.course_id
    topics = list(
        Topic.objects.filter(course_id=course_id)
        .annotate(step_total=Count("lecture__steps"))
        .order_by("order")
    )
    lecture = dict(
        LectureProgress.objects.filter(student=student, topic__course_id=course_id).values_list(
            "topic_id", "max_step"
        )
    )
    quiz: dict[int, int] = {}
    for topic_id, score, max_score in QuizAttempt.objects.filter(
        student=student, topic__course_id=course_id, submitted_at__isnull=False, preview=False
    ).values_list("topic_id", "score", "max_score"):
        quiz[topic_id] = max(quiz.get(topic_id, 0), _percent(score, max_score))
    assignments = set(
        Assignment.objects.filter(course_id=course_id).values_list("topic_code", flat=True)
    )
    independent_topics = set(
        AssignmentStep.objects.filter(
            assignment__course_id=course_id, kind=WorkKind.INDEPENDENT
        ).values_list("assignment__topic_code", flat=True)
    )
    worked = set(
        LabWork.objects.filter(student=student, section=section).values_list("topic_id", flat=True)
    )
    lab_best = _official(student, course_id, WorkKind.LAB)
    independent_done = _official(student, course_id, WorkKind.INDEPENDENT)

    def lab(topic: Topic) -> dict[str, Any] | None:
        if topic.code not in assignments:
            return None
        if topic.code in lab_best:
            best = lab_best[topic.code]
            return {"status": "submitted", "score": f"{best:.2f}" if best is not None else None}
        status = "in_progress" if topic.pk in worked else "not_started"
        return {"status": status, "score": None}

    def independent(topic: Topic) -> dict[str, Any] | None:
        if topic.code not in independent_topics:
            return None
        return {"status": "submitted" if topic.code in independent_done else "not_started"}

    locks = section_locks(student, section)
    rows = []
    for topic in topics:
        lock = locks.get(topic.pk, OPEN)
        total = int(topic.step_total)
        step = min(lecture.get(topic.pk, 0), total)
        rows.append(
            {
                "code": topic.code,
                "title": topic.title,
                "order": topic.order,
                "lecture": {"step": step, "total": total, "completed": total > 0 and step >= total},
                "quiz": {"attempted": topic.pk in quiz, "best": quiz.get(topic.pk)},
                "lab": lab(topic),
                "independent": independent(topic),
                "locked": lock.topic is not None,
                "lock_reason": lock.topic.message if lock.topic is not None else None,
                "locks": {
                    "topic": _lock(lock.topic),
                    "lab": _lock(lock.lab),
                    "quiz": _lock(lock.quiz),
                },
            }
        )
    return rows
