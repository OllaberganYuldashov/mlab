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
- **Faollik** — GRD-02 (#302): qatnashish, muddatida topshirish va muntazamlik o'rtachasi
  (`apps.grading.activity`); talaba guruhda emas yoki oyna hali o'tkazilmagan — `available=False`.

`available=False` — manba hali yo'q yoki kursda shu turdagi ish yo'q (UI "hali hisoblanmaydi"
deb ko'rsatadi). Bu tavsiya ball: tasdiqlash — GRD-03 (#303).

`compute_many` — bitta kurs uchun ko'p talaba (jurnal, GRD-04): so'rovlar soni talabalar soniga
bog'liq emas (4 ta + faollik uchun ko'pi bilan 6 ta). Kasr hisob `Fraction` da — float yo'q,
yaxlitlash faqat oxirida.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

from django.db.models import Count, Max, Q

from apps.accounts.models import User
from apps.courses.models import Course, Question, QuizAttempt
from apps.grading.activity import activity_many
from apps.grading.models import (
    FinalGrade,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Understanding,
    WorkKind,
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
class ConfirmedGrade:
    score: Decimal
    recommended: Decimal
    overridden: bool
    reason: str
    confirmed_by: str
    confirmed_at: datetime


@dataclass(frozen=True)
class FinalScore:
    total: Decimal
    recommended: Decimal
    components: tuple[Component, ...]
    confirmed: ConfirmedGrade | None = None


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


def _assignment_scores(
    course: Course, ids: list[int]
) -> tuple[dict[int, Fraction], dict[int, Fraction]]:
    """Talaba -> (amaliy, mustaqil) topshiriqlar bo'yicha rasmiy ballar yig'indisi / 100."""
    practical: dict[int, Fraction] = defaultdict(Fraction)
    independent: dict[int, Fraction] = defaultdict(Fraction)
    rows = (
        Submission.objects.filter(
            student_assignment__student_id__in=ids,
            student_assignment__assignment__course=course,
            student_assignment__preview=False,  # AGR-10: o'qituvchining ko'rib chiqishi
            status=SubmissionStatus.DONE,
        )
        .exclude(policy=SubmissionPolicy.PRACTICE)
        .exclude(understanding=Understanding.PENDING)
        .values("student_assignment__student_id", "student_assignment__assignment_id", "kind")
        .annotate(best=Max("final_score"))
        .values_list("student_assignment__student_id", "kind", "best")
    )
    for student_id, kind, best in rows:
        if best is None:
            continue
        bucket = independent if kind == WorkKind.INDEPENDENT else practical
        bucket[student_id] += Fraction(best) / 100
    return practical, independent


def _knowledge(course: Course, ids: list[int]) -> dict[int, Fraction]:
    """Talaba -> testli mavzular bo'yicha eng yaxshi ulushlar yig'indisi."""
    active_topics = Question.objects.filter(topic__course=course, is_active=True).values("topic_id")
    best: dict[tuple[int, int], Fraction] = {}
    rows = QuizAttempt.objects.filter(
        student_id__in=ids,
        topic_id__in=active_topics,
        submitted_at__isnull=False,
        preview=False,  # AGR-10 (#650): o'qituvchining ko'rib chiqishi
    ).values_list("student_id", "topic_id", "score", "max_score")
    for student_id, topic_id, score, max_score in rows:
        if score is None or not max_score:  # submitted_at bor - score ham bor (DB cheklovi)
            continue
        ratio = Fraction(score, max_score)
        key = (student_id, topic_id)
        if ratio > best.get(key, Fraction(-1)):
            best[key] = ratio
    sums: dict[int, Fraction] = defaultdict(Fraction)
    for (student_id, _), ratio in best.items():
        sums[student_id] += ratio
    return sums


def compute_many(course: Course, student_ids: Iterable[int]) -> dict[int, FinalScore]:
    ids = list(dict.fromkeys(student_ids))
    if not ids:
        return {}
    counts = (
        Course.objects.filter(pk=course.pk)
        .annotate(
            n_assignments=Count("assignments", distinct=True),
            n_independent=Count(
                "assignments",
                filter=Q(assignments__steps__kind=WorkKind.INDEPENDENT),
                distinct=True,
            ),
            n_topics=Count("topics", filter=Q(topics__questions__is_active=True), distinct=True),
        )
        .values("n_assignments", "n_independent", "n_topics")
        .get()
    )
    n_assignments = int(counts["n_assignments"])
    n_independent = int(counts["n_independent"])
    n_topics = int(counts["n_topics"])
    w = weights(course)
    practical, independent = _assignment_scores(course, ids) if n_assignments else ({}, {})
    knowledge = _knowledge(course, ids) if n_topics else {}
    activity = activity_many(course, ids)
    grades = {
        g.student_id: ConfirmedGrade(
            score=g.confirmed_score,
            recommended=g.recommended_score,
            overridden=g.confirmed_score != g.recommended_score,
            reason=g.reason,
            confirmed_by=g.confirmed_by.full_name,
            confirmed_at=g.confirmed_at,
        )
        for g in FinalGrade.objects.filter(course=course, student_id__in=ids).select_related(
            "confirmed_by"
        )
    }
    zero = Fraction(0)
    result: dict[int, FinalScore] = {}
    for student_id in ids:
        components = (
            _component(
                "practical",
                w["practical"],
                practical.get(student_id, zero) / n_assignments if n_assignments else zero,
                available=n_assignments > 0,
            ),
            _component(
                "independent",
                w["independent"],
                independent.get(student_id, zero) / n_independent if n_independent else zero,
                available=n_independent > 0,
            ),
            _component(
                "knowledge",
                w["knowledge"],
                knowledge.get(student_id, zero) / n_topics if n_topics else zero,
                available=n_topics > 0,
            ),
            _component(
                "activity",
                w["activity"],
                activity[student_id].ratio or zero,
                available=activity[student_id].available,
            ),
        )
        recommended = sum((c.points for c in components), Decimal("0.00"))
        confirmed = grades.get(student_id)
        result[student_id] = FinalScore(
            total=confirmed.score if confirmed is not None else recommended,
            recommended=recommended,
            components=components,
            confirmed=confirmed,
        )
    return result


def compute(student: User, course: Course) -> FinalScore:
    return compute_many(course, [student.pk])[student.pk]
