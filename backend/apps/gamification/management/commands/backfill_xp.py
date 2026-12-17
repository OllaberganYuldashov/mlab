"""`manage.py backfill_xp` (GAM-01, #576; ADR-0013): mavjud ma'lumotdan XP — idempotent.

O'tgan hodisalar asl vaqti va tartibida o'tkaziladi (kunlik chegara o'sha kun bo'yicha).
Har talaba — alohida tranzaksiya. Qayta ishga tushirish xavfsiz: allaqachon qayd etilgan hodisa
o'tkazib yuboriladi.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from functools import partial
from typing import Any

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.courses.models import LectureProgress, QuizAttempt
from apps.gamification import service
from apps.gamification.models import XpEvent
from apps.grading.models import Submission, SubmissionStatus, Understanding

# (talaba, vaqt, tartib, chaqiruv): bir vaqtdagi hodisalar barqaror tartibda.
Item = tuple[int, datetime, int, Callable[[], None]]


def _items() -> list[Item]:
    items: list[Item] = []
    for pk, student_id, topic_id, done in LectureProgress.objects.filter(
        completed_at__isnull=False
    ).values_list("pk", "student_id", "topic_id", "completed_at"):
        assert done is not None  # noqa: S101 — filtr kafolatlaydi
        call = partial(service.award_lecture, student_id, topic_id, done)
        items.append((student_id, done, pk, call))
    for attempt in QuizAttempt.objects.filter(submitted_at__isnull=False, preview=False).order_by(
        "pk"
    ):
        at = attempt.submitted_at
        assert at is not None  # noqa: S101 — filtr kafolatlaydi
        items.append((attempt.student_id, at, attempt.pk, partial(service.award_quiz, attempt, at)))
    for pk, student_id, finished, answered, understanding in Submission.objects.filter(
        status=SubmissionStatus.DONE, student_assignment__preview=False
    ).values_list(
        "pk", "student_assignment__student_id", "finished_at", "answered_at", "understanding"
    ):
        answered_now = understanding in (Understanding.PASSED, Understanding.FAILED)
        at = answered if answered_now and answered is not None else finished
        if at is None:
            continue
        items.append((student_id, at, pk, partial(service.award_submission, pk, at)))
    items.sort(key=lambda item: item[:3])
    return items


class Command(BaseCommand):
    help = "Mavjud ma'ruza, test va topshiriqlardan XP hodisalarini yaratadi (idempotent)."

    def handle(self, *args: Any, **options: Any) -> None:
        before = XpEvent.objects.count()
        items = _items()
        by_student: dict[int, list[Callable[[], None]]] = {}
        for student_id, _, _, call in items:
            by_student.setdefault(student_id, []).append(call)
        for calls in by_student.values():
            with transaction.atomic():
                for call in calls:
                    call()
        created = XpEvent.objects.count() - before
        self.stdout.write(
            f"backfill_xp: {len(items)} ta hodisa ko'rildi, {created} ta yangi XP yozuvi "
            f"({len(by_student)} talaba)."
        )
