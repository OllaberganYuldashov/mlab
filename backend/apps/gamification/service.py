"""XP berish (GAM-01, #576; ADR-0013): server tasdiqlagan hodisalardan, bir marta, kunlik chegara
bilan.

Chaqiruvchilar (asosiy yozuv bilan bitta tranzaksiyada): `courses.progress.record_lecture_step`,
`courses.quiz._finalize`, `grading.service.grade` va `grading.service.answer`. Mijozdan XP
so'rovi yo'q.

Bitta talabaning XP yozuvlari `pg_advisory_xact_lock(576, student_id)` ostida: kunlik chegara va
"ball
oshishi" yig'indisi parallel tranzaksiyalarda ham oshib ketmaydi; unikal kalit — oxirgi himoya.
Rasmiy bahoga ta'sir yo'q: `grading.final` bu modulni o'qimaydi.

Nishonlar (GAM-03, #577) — XP hodisasidan keyin, o'sha qulf va tranzaksiya ichida (`_grant_badges`);
shartlar — `rules.py`. Daraja (GAM-02) — `profile` da jami XP dan.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from django.db import connection, transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

from apps.courses.models import QuizAttempt
from apps.gamification import rules
from apps.gamification.models import Badge, XpEvent, XpKind
from apps.gamification.rules import BadgeCode
from apps.grading.models import (
    AssignmentStep,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Understanding,
    WorkKind,
)
from config.api import api_datetime

TASHKENT = ZoneInfo("Asia/Tashkent")
DAILY_CAP = 150
LECTURE_XP = 10
QUIZ_XP = 10
LAB_XP = 20
INDEPENDENT_XP = 15
QUIZ_SCORE_MAX = 10  # har 10% uchun 1
LAB_SCORE_MAX = 20  # har 5% uchun 1
_LOCK_CLASS = 576  # pg_advisory_xact_lock(classid, objid): boshqa qulflar bilan to'qnashmasin


def xp_day(at: datetime) -> date:
    """Asia/Tashkent sanasi (server UTC'da ishlaydi; `TIME_ZONE` env bilan o'zgarsa ham)."""
    return at.astimezone(TASHKENT).date()


def _lock(student_id: int) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s, %s)", [_LOCK_CLASS, student_id])


def _record(student_id: int, kind: XpKind, source_id: int, points: int, at: datetime) -> None:
    """Qulf ostida: hodisa birinchi marta bo'lsa — kunlik chegaraga qadar qo'shiladi.

    Chegaradan keyin ham qator yoziladi (`amount` = 0 gacha): hodisa qayta hisoblanmaydi.
    """
    if points <= 0:
        return
    if XpEvent.objects.filter(student_id=student_id, kind=kind, source_id=source_id).exists():
        return
    day = xp_day(at)
    used = (
        XpEvent.objects.filter(student_id=student_id, day=day).aggregate(s=Sum("amount"))["s"] or 0
    )
    XpEvent.objects.create(
        student_id=student_id,
        kind=kind,
        source_id=source_id,
        points=points,
        amount=max(0, min(points, DAILY_CAP - used)),
        day=day,
    )


def _prior_points(student_id: int, kind: XpKind, source_ids: list[int]) -> int:
    rows = XpEvent.objects.filter(student_id=student_id, kind=kind, source_id__in=source_ids)
    return int(rows.aggregate(s=Sum("points"))["s"] or 0)


def _streak(student_id: int, at: datetime) -> bool:
    """`at` haftasi va undan oldingi `STREAK_WEEKS - 1` hafta (dushanba-yakshanba, Toshkent) — har
    birida XP hodisasi bor."""
    day = xp_day(at)
    start = day - timedelta(days=day.weekday(), weeks=rules.STREAK_WEEKS - 1)
    end = day + timedelta(days=6 - day.weekday())
    days = (
        XpEvent.objects.filter(student_id=student_id, day__gte=start, day__lte=end)
        .values_list("day", flat=True)
        .distinct()
    )
    return {(d - start).days // 7 for d in days} >= set(range(rules.STREAK_WEEKS))


def _grant_badges(student_id: int, at: datetime, extra: Iterable[BadgeCode] = ()) -> None:
    """Qulf ostida: shart bajarilgan va hali berilmagan nishonlar (`rules.py`). `extra` —
    chaqiruvchi tekshirgan shartlar (100% natija)."""
    owned = set(Badge.objects.filter(student_id=student_id).values_list("code", flat=True))
    if owned >= set(BadgeCode.values):
        return
    counts = dict(
        XpEvent.objects.filter(student_id=student_id)
        .values("kind")
        .annotate(n=Count("pk"))
        .values_list("kind", "n")
    )
    earned = set(extra)
    if counts.get(XpKind.LAB_SUBMITTED):
        earned.add(BadgeCode.FIRST_LAB)
    if counts.get(XpKind.INDEPENDENT_SUBMITTED):
        earned.add(BadgeCode.FIRST_INDEPENDENT)
    if counts.get(XpKind.LECTURE_COMPLETED, 0) >= rules.FIVE_LECTURES:
        earned.add(BadgeCode.FIVE_LECTURES)
    if BadgeCode.STREAK_3_WEEKS not in owned and _streak(student_id, at):
        earned.add(BadgeCode.STREAK_3_WEEKS)
    Badge.objects.bulk_create(
        Badge(student_id=student_id, code=code, awarded_at=at)
        for code in BadgeCode
        if code in earned and code not in owned
    )


def award_lecture(student_id: int, topic_id: int, at: datetime) -> None:
    """Ma'ruzaning oxirgi qadami birinchi marta ko'rildi (`completed_at` qo'yildi)."""
    with transaction.atomic():
        _lock(student_id)
        _record(student_id, XpKind.LECTURE_COMPLETED, topic_id, LECTURE_XP, at)
        _grant_badges(student_id, at)


def award_quiz(attempt: QuizAttempt, at: datetime) -> None:
    """Yakunlangan test urinishi: mavzu bo'yicha birinchisi va natija oshishi. Preview — XP'siz."""
    if attempt.preview or attempt.submitted_at is None:
        return
    with transaction.atomic():
        _lock(attempt.student_id)
        _record(attempt.student_id, XpKind.QUIZ_SUBMITTED, attempt.topic_id, QUIZ_XP, at)
        earlier = list(
            QuizAttempt.objects.filter(
                student_id=attempt.student_id,
                topic_id=attempt.topic_id,
                preview=False,
                submitted_at__isnull=False,
                number__lte=attempt.number,
            ).values_list("pk", "score", "max_score")
        )
        best = max(
            ((score or 0) * 100 // max_score for _, score, max_score in earlier if max_score),
            default=0,
        )
        target = min(QUIZ_SCORE_MAX, best // 10)
        ids = [pk for pk, _, _ in earlier]
        delta = target - _prior_points(attempt.student_id, XpKind.QUIZ_SCORE, ids)
        _record(attempt.student_id, XpKind.QUIZ_SCORE, attempt.pk, delta, at)
        perfect = [BadgeCode.PERFECT_QUIZ] if best >= 100 else []
        _grant_badges(attempt.student_id, at, perfect)


def _counted(submission: Submission) -> bool:
    """Rasmiy baholangan urinish: tugagan, mashq emas, tushunish javobi kutilmaydi, preview emas."""
    return (
        submission.status == SubmissionStatus.DONE
        and submission.policy != SubmissionPolicy.PRACTICE
        and submission.understanding != Understanding.PENDING
        and not submission.student_assignment.preview
    )


def _counted_rows(submission: Submission) -> list[tuple[int, Decimal | None]]:
    return list(
        Submission.objects.filter(
            student_assignment_id=submission.student_assignment_id,
            kind=submission.kind,
            status=SubmissionStatus.DONE,
            pk__lte=submission.pk,
        )
        .exclude(policy=SubmissionPolicy.PRACTICE)
        .exclude(understanding=Understanding.PENDING)
        .values_list("pk", "final_score")
    )


def award_submission(submission_id: int, at: datetime) -> None:
    """Laboratoriya yoki mustaqil urinish rasmiy baholandi (yoki tushunish savoliga javob
    berildi)."""
    with transaction.atomic():
        submission = (
            Submission.objects.select_related("student_assignment").filter(pk=submission_id).first()
        )
        if submission is None or not _counted(submission):
            return
        record = submission.student_assignment
        student_id, assignment_id = record.student_id, record.assignment_id
        _lock(student_id)
        if submission.kind == WorkKind.INDEPENDENT:
            _record(student_id, XpKind.INDEPENDENT_SUBMITTED, assignment_id, INDEPENDENT_XP, at)
            _grant_badges(student_id, at)
            return
        _record(student_id, XpKind.LAB_SUBMITTED, assignment_id, LAB_XP, at)
        total = (
            AssignmentStep.objects.filter(assignment_id=assignment_id, kind=WorkKind.LAB).aggregate(
                s=Sum("points")
            )["s"]
            or 0
        )
        rows = _counted_rows(submission)
        best = max((score for _, score in rows if score is not None), default=Decimal(0))
        target = min(LAB_SCORE_MAX, int(best * 100 / total // 5)) if total else 0
        delta = target - _prior_points(student_id, XpKind.LAB_SCORE, [pk for pk, _ in rows])
        _record(student_id, XpKind.LAB_SCORE, submission.pk, delta, at)
        _grant_badges(student_id, at, [BadgeCode.PERFECT_LAB] if total and best >= total else [])


@dataclass(frozen=True)
class XpSummary:
    total: int
    today: int
    daily_cap: int

    @property
    def remaining_today(self) -> int:
        return max(0, self.daily_cap - self.today)


def summary(student_id: int, now: datetime | None = None) -> XpSummary:
    """Jami va bugungi XP — bitta so'rov."""
    today = xp_day(now or timezone.now())
    rows = XpEvent.objects.filter(student_id=student_id)
    agg = rows.aggregate(total=Sum("amount"), today=Sum("amount", filter=Q(day=today)))
    return XpSummary(
        total=int(agg["total"] or 0), today=int(agg["today"] or 0), daily_cap=DAILY_CAP
    )


@dataclass(frozen=True)
class XpProfile:
    """XP, daraja va nishonlar (GAM-02, GAM-03): `GET /api/me/xp` va talaba kartasi (RPT-06)."""

    xp: XpSummary
    level: rules.Level
    badges: dict[str, datetime]  # olingan nishon kodi → berilgan vaqt

    def as_dict(self) -> dict[str, Any]:
        return {
            "total": self.xp.total,
            "today": self.xp.today,
            "daily_cap": self.xp.daily_cap,
            "remaining_today": self.xp.remaining_today,
            "level": self.level.number,
            "title": self.level.title,
            "level_xp": self.level.min_xp,
            "next_level_xp": self.level.next_xp,
            "badges": [
                {
                    "code": code.value,
                    "name": str(code.label),
                    "condition": str(rules.BADGE_CONDITIONS[code.value]),
                    "awarded_at": api_datetime(self.badges.get(code.value)),
                }
                for code in BadgeCode
            ],
        }


def profile(student_id: int, now: datetime | None = None) -> XpProfile:
    """Ikki so'rov: XP yig'indisi va nishonlar."""
    xp = summary(student_id, now)
    badges = dict(Badge.objects.filter(student_id=student_id).values_list("code", "awarded_at"))
    return XpProfile(xp=xp, level=rules.level_for(xp.total), badges=badges)
