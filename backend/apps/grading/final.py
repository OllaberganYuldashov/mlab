"""100 ballik yakuniy natija (GRD-01; I5-02, #301): komponentlar va kurs vaznlari bitta joyda.

Komponent foizi (0..100) x kurs vazni = ball. Jami — komponentlarning (2 xonagacha yaxlitlangan)
ballari yig'indisi: talaba ko'rgan qatorlar yig'indisi jamiga aynan teng bo'ladi.

- **Amaliy** — kursdagi har topshiriq bo'yicha rasmiy eng yuqori ball (AGR-06: baholangan, mashq
  emas, tushunish savollari javobi kutilmayotgan; kechikkanda jarimadan keyingi ball), hamma
  topshiriqlar bo'yicha o'rtacha. Topshirilmagan topshiriq — 0.
- **Bilim** — savollar banki bor har mavzu testi bo'yicha eng yaxshi topshirilgan urinish
  (`score / max_score`), o'rtacha. Urinilmagan mavzu — 0.
- **Jamoaviy** — R1'da yo'q (SRS GRD-01): vazni amaliyga qo'shiladi (`TEAM_ENABLED`).
- **Mustaqil** — mustaqil topshiriqni topshirish va baholash hali yo'q (#376): 0, `available=False`.
- **Faollik** — GRD-02 (#302) ulangungacha 0, `available=False`.

`available=False` — manba hali yo'q yoki kursda shu turdagi ish yo'q (UI "hali hisoblanmaydi"
deb ko'rsatadi). Bu tavsiya ball: tasdiqlash — GRD-03 (#303).

`compute_many` — bitta kurs uchun ko'p talaba (jurnal, GRD-04): so'rovlar soni talabalar soniga
bog'liq emas (4 ta). Kasr hisob `Fraction` da — float yo'q, yaxlitlash faqat oxirida.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

from django.db.models import Max

from apps.accounts.models import User
from apps.courses.models import Course, Question, QuizAttempt
from apps.grading.models import (
    Assignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Understanding,
)

TEAM_ENABLED = False  # R2 (TEAM): jamoaviy topshiriq paydo bo'lganda komponent sifatida qo'shiladi
CENT = Decimal("0.01")
ORDER = ("practical", "independent", "knowledge", "activity")


@dataclass(frozen=True)
class Component:
    key: str
    weight: int
    percent: Decimal  # 0..100, 2 xona
    points: Decimal  # weight * percent / 100, 2 xona
    available: bool


@dataclass(frozen=True)
class FinalScore:
    total: Decimal
    components: tuple[Component, ...]


def _cents(value: Fraction) -> Decimal:
    return (Decimal(value.numerator) / Decimal(value.denominator)).quantize(CENT, ROUND_HALF_UP)


def weights(course: Course) -> dict[str, int]:
    practical = course.weight_practical
    if not TEAM_ENABLED:
        practical += course.weight_team
    return {
        "practical": practical,
        "independent": course.weight_independent,
        "knowledge": course.weight_knowledge,
        "activity": course.weight_activity,
    }


def _component(key: str, weight: int, ratio: Fraction, *, available: bool) -> Component:
    return Component(
        key=key,
        weight=weight,
        percent=_cents(ratio * 100),
        points=_cents(ratio * weight),
        available=available,
    )


def _practical(course: Course, ids: list[int]) -> tuple[int, dict[int, Fraction]]:
    """(topshiriqlar soni, talaba → ballar yig'indisi / 100)."""
    total = Assignment.objects.filter(course=course).count()
    sums: dict[int, Fraction] = defaultdict(Fraction)
    rows = (
        Submission.objects.filter(
            student_assignment__student_id__in=ids,
            student_assignment__assignment__course=course,
            status=SubmissionStatus.DONE,
        )
        .exclude(policy=SubmissionPolicy.PRACTICE)
        .exclude(understanding=Understanding.PENDING)
        .values("student_assignment__student_id", "student_assignment__assignment_id")
        .annotate(best=Max("final_score"))
        .values_list("student_assignment__student_id", "best")
    )
    for student_id, best in rows:
        if best is not None:
            sums[student_id] += Fraction(best) / 100
    return total, sums


def _knowledge(course: Course, ids: list[int]) -> tuple[int, dict[int, Fraction]]:
    """(testli mavzular soni, talaba → mavzular bo'yicha eng yaxshi ulushlar yig'indisi)."""
    topics = set(
        Question.objects.filter(topic__course=course, is_active=True)
        .values_list("topic_id", flat=True)
        .distinct()
    )
    best: dict[tuple[int, int], Fraction] = {}
    rows = QuizAttempt.objects.filter(
        student_id__in=ids, topic_id__in=topics, submitted_at__isnull=False
    ).values_list("student_id", "topic_id", "score", "max_score")
    for student_id, topic_id, score, max_score in rows:
        if score is None or not max_score:  # submitted_at bor — score ham bor (DB cheklovi)
            continue
        ratio = Fraction(score, max_score)
        key = (student_id, topic_id)
        if ratio > best.get(key, Fraction(-1)):
            best[key] = ratio
    sums: dict[int, Fraction] = defaultdict(Fraction)
    for (student_id, _), ratio in best.items():
        sums[student_id] += ratio
    return len(topics), sums


def compute_many(course: Course, student_ids: Iterable[int]) -> dict[int, FinalScore]:
    ids = list(dict.fromkeys(student_ids))
    w = weights(course)
    n_assignments, practical = _practical(course, ids)
    n_topics, knowledge = _knowledge(course, ids)
    zero = Fraction(0)
    result: dict[int, FinalScore] = {}
    for student_id in ids:
        components = (
            _component(
                "practical",
                w["practical"],
                practical[student_id] / n_assignments if n_assignments else zero,
                available=n_assignments > 0,
            ),
            _component("independent", w["independent"], zero, available=False),
            _component(
                "knowledge",
                w["knowledge"],
                knowledge[student_id] / n_topics if n_topics else zero,
                available=n_topics > 0,
            ),
            _component("activity", w["activity"], zero, available=False),
        )
        result[student_id] = FinalScore(
            total=sum((c.points for c in components), Decimal("0.00")), components=components
        )
    return result


def compute(student: User, course: Course) -> FinalScore:
    return compute_many(course, [student.pk])[student.pk]
