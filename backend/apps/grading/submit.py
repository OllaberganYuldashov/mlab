"""Topshirish: yangi urinish, ochiq urinish cheklovi va cooldown (AGR-02, AGR-06; #547, #675).

`enqueue()` yozuvni yaratadi va tranzaksiya commit bo'lgach Celery vazifasini qo'yadi; baholash —
`worker.grade()`.
"""

from __future__ import annotations

import logging
import math
from collections.abc import Callable
from datetime import datetime

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.grading import queue
from apps.grading.code_flags import code_flags
from apps.grading.models import (
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    WorkKind,
)
from apps.grading.queue import COOLDOWN, TIMEOUT_STREAK, notify, queue_depth, timed_out

logger = logging.getLogger("mlab.grading")


class SubmissionPending(Exception):
    """Shu topshiriqda navbatda yoki tekshirilayotgan urinish bor (bir vaqtda bittasi)."""


class SubmissionCooldown(Exception):
    """#547: talabaning oxirgi urinishlarida ketma-ket vaqt tugadi — `retry_after` soniya kutadi."""

    def __init__(self, retry_after: int) -> None:
        super().__init__(f"cooldown {retry_after} s")
        self.retry_after = retry_after


def _recent_timeouts(
    student_id: int, exclude: int | None = None
) -> list[tuple[bool, datetime | None]]:
    """Talabaning oxirgi `TIMEOUT_STREAK` ta baholangan urinishi: (vaqt tugadimi, tugash vaqti).

    Barcha topshiriqlar bo'yicha: launcher slotlari umumiy (adolat talaba bo'yicha).
    """
    rows = Submission.objects.filter(
        student_assignment__student_id=student_id, status=SubmissionStatus.DONE
    )
    if exclude is not None:
        rows = rows.exclude(pk=exclude)
    latest = rows.order_by("-finished_at", "-pk").values_list("result", "finished_at")
    return [(timed_out(result), finished) for result, finished in latest[:TIMEOUT_STREAK]]


def cooldown_left(student_id: int, now: datetime | None = None) -> int:
    """#547: ketma-ket `TIMEOUT_STREAK` ta vaqt tugashidan keyin qolgan kutish (s); 0 — yo'q."""
    recent = _recent_timeouts(student_id)
    if len(recent) < TIMEOUT_STREAK or not all(flag for flag, _ in recent):
        return 0
    last = recent[0][1]
    if last is None:
        return 0
    left: float = (last + COOLDOWN - (now or timezone.now())).total_seconds()
    return max(0, math.ceil(left))


def timeout_streak(submission: Submission) -> bool:
    """Shu urinish bilan ketma-ket `TIMEOUT_STREAK` ta vaqt tugashi bo'ldimi."""
    student_id = submission.student_assignment.student_id
    previous = _recent_timeouts(student_id, exclude=submission.pk)[: TIMEOUT_STREAK - 1]
    return len(previous) == TIMEOUT_STREAK - 1 and all(flag for flag, _ in previous)


def enqueue(
    record: StudentAssignment,
    code: str,
    policy: str = SubmissionPolicy.ON_TIME,
    penalty_percent: int = 0,
    dispatch: Callable[[int], None] | None = None,
    kind: str = WorkKind.LAB,
) -> Submission:
    """Yangi urinish (AGR-06: har biri alohida yozuv). Vazifa faqat commit'dan keyin qo'yiladi.

    Ochiq urinish bo'lsa — `SubmissionPending` (qisman unique indeks; poyga ham to'xtaydi).
    Ketma-ket vaqt tugashidan keyin — `SubmissionCooldown` (#547).
    """
    if wait := cooldown_left(record.student_id):
        logger.info(
            "grading.cooldown",
            extra={"event": "grading.cooldown", "student_id": record.student_id, "wait_s": wait},
        )
        raise SubmissionCooldown(wait)
    try:
        with transaction.atomic():
            submission = Submission.objects.create(
                student_assignment=record,
                kind=kind,
                code=code,
                code_flags=code_flags(code),
                policy=policy,
                penalty_percent=penalty_percent if policy == SubmissionPolicy.LATE else 0,
            )
    except IntegrityError as exc:
        raise SubmissionPending from exc
    send = dispatch or queue._dispatch
    transaction.on_commit(lambda: send(submission.pk))
    notify(submission, record.student_id)
    logger.info(
        "grading.queued",
        extra={"event": "grading.queued", "submission_id": submission.pk, **queue_depth()},
    )
    return submission
