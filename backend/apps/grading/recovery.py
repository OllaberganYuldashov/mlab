"""Navbatni tiklash: osilgan yozuvlar sweeper'i va infratuzilma xatosidan keyin qayta baholash.

AGR-04 (I3-18, #410): commit va navbatga qo'yish orasida broker yiqilsa — `requeue_stale()`
(davriy) qayta qo'yadi (bir yozuv `REQUEUE_INTERVAL` da bir marta). Worker `MAX_ATTEMPTS` marta
o'lsa — `error/worker_lost`. AGR-02 (#489): `regrade_errors()` — `manage.py regrade_submissions`.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime
from functools import partial
from typing import NamedTuple

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from apps.grading import queue
from apps.grading.models import Submission, SubmissionStatus
from apps.grading.queue import (
    MAX_ATTEMPTS,
    REQUEUE_INTERVAL,
    STALE_QUEUED,
    STALE_RUNNING,
    WORKER_LOST,
    _notify_by_id,
    notify,
    queue_depth,
)
from apps.grading.worker import log_worker_lost

logger = logging.getLogger("mlab.grading")


def requeue_stale(
    dispatch: Callable[[int], None] = queue._dispatch,
    limit: int = 100,
    now: datetime | None = None,
) -> int:
    """Navbatga yetib bormagan yoki worker o'lgani sababli osilgan yozuvlarni qayta qo'yadi.

    `grade()` idempotent — keraksiz qayta qo'yish zarar qilmaydi, lekin chegaralangan (#410):
    - bir yozuv `REQUEUE_INTERVAL` da ko'pi bilan bir marta (`requeued_at` belgisi);
    - `MAX_ATTEMPTS` ga yetgan osilgan `running` qayta yuborilmaydi — `error/worker_lost`.
    Davriy (Celery beat, har daqiqa) — I3-18. Qaytaradi: yuborilganlar soni.
    """
    now = now or timezone.now()
    stale_running = Q(status=SubmissionStatus.RUNNING, started_at__lt=now - STALE_RUNNING)
    exhausted = list(
        Submission.objects.filter(stale_running, attempts__gte=MAX_ATTEMPTS)
        .order_by("created_at")
        .values_list("pk", "attempts")[:limit]
    )
    for pk, attempts in exhausted:
        failed = Submission.objects.filter(stale_running, pk=pk, attempts=attempts).update(
            status=SubmissionStatus.ERROR, error=WORKER_LOST, finished_at=now
        )
        if failed:
            _notify_by_id(pk)
            log_worker_lost(pk, attempts)
    ids = list(
        Submission.objects.filter(
            Q(status=SubmissionStatus.QUEUED, created_at__lt=now - STALE_QUEUED)
            | (stale_running & Q(attempts__lt=MAX_ATTEMPTS)),
            Q(requeued_at__isnull=True) | Q(requeued_at__lte=now - REQUEUE_INTERVAL),
        )
        .order_by("created_at")
        .values_list("pk", flat=True)[:limit]
    )
    # Belgi yuborishdan oldin: dispatch yiqilsa ham keyingi daqiqada to'lqin takrorlanmaydi.
    Submission.objects.filter(pk__in=ids).update(requeued_at=now)
    for pk in ids:
        dispatch(pk)
    if ids:
        logger.warning(
            "grading.requeued",
            extra={"event": "grading.requeued", "count": len(ids), **queue_depth()},
        )
    return len(ids)


class RegradeResult(NamedTuple):
    requeued: list[int]
    skipped: list[int]  # talabada shu turdagi ochiq urinish bor (`grading_submission_one_open`)


def regrade_errors(
    error: str,
    since: datetime,
    *,
    dry_run: bool = False,
    dispatch: Callable[[int], None] | None = None,
) -> RegradeResult:
    """#489 (AGR-02): `error/<error>` yozuvlarini (`finished_at >= since`) qayta navbatga qo'yadi.

    Infratuzilma tiklangach (masalan, Docker daemon) qo'lda SQL o'rniga. Har yozuv alohida
    tranzaksiyada: shartli UPDATE (`status=error`) — parallel o'zgarish bilan poyga yo'q; audit
    (ADM-02, aktor — tizim) va vazifa commit'dan keyin. Ochiq urinishi bor talaba o'tkazib
    yuboriladi.
    """
    from apps.audit import record as audit_record
    from apps.audit.models import Action

    candidates = list(
        Submission.objects.filter(
            status=SubmissionStatus.ERROR, error=error, finished_at__gte=since
        )
        .order_by("finished_at", "pk")
        .values_list("pk", "attempts", "student_assignment__student_id")
    )
    if dry_run:
        return RegradeResult([pk for pk, _, _ in candidates], [])
    send = dispatch or queue._dispatch
    requeued: list[int] = []
    skipped: list[int] = []
    now = timezone.now()
    for pk, attempts, student_id in candidates:
        try:
            with transaction.atomic():
                updated = Submission.objects.filter(
                    pk=pk, status=SubmissionStatus.ERROR, error=error
                ).update(
                    status=SubmissionStatus.QUEUED,
                    error="",
                    attempts=0,
                    started_at=None,
                    finished_at=None,
                    requeued_at=now,
                )
                if not updated:
                    continue
                submission = Submission.objects.get(pk=pk)
                audit_record(
                    Action.SUBMISSION_REGRADED,
                    actor=None,
                    target=submission,
                    before={"status": "error", "error": error, "attempts": attempts},
                    after={"status": "queued"},
                )
                transaction.on_commit(partial(send, pk))
                notify(submission, student_id)
        except IntegrityError:
            skipped.append(pk)
            continue
        requeued.append(pk)
    logger.warning(
        "grading.regraded",
        extra={
            "event": "grading.regraded",
            "error": error,
            "requeued": len(requeued),
            "skipped": len(skipped),
        },
    )
    return RegradeResult(requeued, skipped)
