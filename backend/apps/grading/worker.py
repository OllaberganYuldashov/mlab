"""Baholash (worker'da): egallash, sandbox, natijani tekshirish va yozish (AGR-02..06; #675).

`grade()` yozuvni qulf ostida "egallaydi", sandbox'ni chaqiradi, natijani yozadi.

Idempotentlik: vazifa bir necha marta yetkazilsa ham (acks_late, worker o'ldi, sweeper) yozuv
faqat `queued` (yoki osilib qolgan `running`) bo'lsa egallanadi; natija faqat o'sha egallashning
`attempts` raqami mos kelsa yoziladi — ikki worker bir yozuvni ikki marta baholamaydi.

Qayta urinish faqat infratuzilma xatosida (`SandboxUnavailable`), `MAX_ATTEMPTS` gacha, eksponensial
kutish va jitter bilan (vazifada). Talaba kodi xatosi — oddiy natija (0 ball), qayta urinilmaydi.
"""

from __future__ import annotations

import logging
import random
import time
from typing import Any

from django.db import DatabaseError, transaction
from django.utils import timezone

from apps.courses.models import Topic
from apps.gamification import service as xp
from apps.grading.code_flags import REPEATED_TIMEOUT
from apps.grading.models import (
    AssignmentStep,
    Submission,
    SubmissionStatus,
    TestFile,
    TestKind,
    Understanding,
    WorkKind,
)
from apps.grading.queue import (
    BUSY_GRACE,
    GRADING_BUDGET,
    MAX_ATTEMPTS,
    QUESTIONS_PER_ATTEMPT,
    STALE_RUNNING,
    TIME_LIMIT,
    WORKER_LOST,
    _notify_by_id,
    broadcast_positions,
    timed_out,
)
from apps.grading.results import step_breakdown
from apps.grading.sandbox import SandboxBusy, SandboxUnavailable, get_sandbox
from apps.grading.submit import timeout_streak
from apps.sections.models import Membership
from apps.sections.policy import apply_late_penalty

logger = logging.getLogger("mlab.grading")

# Bitta urinish natijasidagi test qatorlari (#204: soxta qatorlar bilan to'ldirishga qarshi).
MAX_RESULT_TESTS = 500


class RetryLater(Exception):
    """Infratuzilma xatosi: vazifa keyinroq qayta urinsin (yozuv `queued` ga qaytarildi).

    `busy` — launcher band edi va urinish sanalmadi (#488): Celery ko'proq qayta urinadi.
    """

    def __init__(self, message: str, *, busy: bool = False) -> None:
        super().__init__(message)
        self.busy = busy


def _claim(submission_id: int) -> Submission | None:
    """Yozuvni egallaydi (`running`, `attempts + 1`). `None` — egallab bo'lmaydi.

    Osilgan `running` (worker o'ldi: OOM, SIGKILL) `MAX_ATTEMPTS` ga yetgan bo'lsa qayta
    egallanmaydi — `error/worker_lost` bo'ladi (#410); qaytgan yozuv holati `error`.
    """
    now = timezone.now()
    with transaction.atomic():
        submission = (
            Submission.objects.select_for_update()
            .select_related("student_assignment__variant")
            .filter(pk=submission_id)
            .first()
        )
        if submission is None:
            return None
        stale = (
            submission.status == SubmissionStatus.RUNNING
            and submission.started_at is not None
            and submission.started_at < now - STALE_RUNNING
        )
        if submission.status != SubmissionStatus.QUEUED and not stale:
            return None
        if stale and submission.attempts >= MAX_ATTEMPTS:
            submission.status = SubmissionStatus.ERROR
            submission.error = WORKER_LOST
            submission.finished_at = now
            submission.save(update_fields=["status", "error", "finished_at"])
            return submission
        submission.status = SubmissionStatus.RUNNING
        submission.started_at = now
        submission.attempts += 1
        # #487: egallangan yozuv endi retry kutmayapti — shu urinishda worker o'lsa, sweeper
        # `STALE_RUNNING` dan keyin darhol qayta yuborsin (`REQUEUE_INTERVAL` emas).
        submission.requeued_at = None
        submission.save(update_fields=["status", "started_at", "attempts", "requeued_at"])
    return submission


def build_payload(submission: Submission) -> dict[str, Any]:
    """Runner kirishi: kod, variant parametrlari va barcha testlar.

    Yashirinlar ham — ular faqat sandbox'ga boradi (AGR-05).
    """
    record = submission.student_assignment
    tests = (
        TestFile.objects.filter(
            step__assignment_id=record.assignment_id, step__kind=submission.kind
        )
        .select_related("step")
        .order_by("step__order", "kind")  # hidden < visible alifbo bo'yicha; tartib barqaror
    )
    return {
        "code": submission.code,
        "params": record.variant.params,
        "time_limit": TIME_LIMIT,
        "budget": GRADING_BUDGET,
        "tests": [{"step": t.step.key, "kind": t.kind, "source": t.source} for t in tests],
    }


def compute_score(result: dict[str, Any], steps: list[tuple[str, int]]) -> int:
    """Qadam bali * o'tgan testlar ulushi (butun son, pastga yaxlitlash — float yo'q).

    Qadamda test natijasi bo'lmasa (test fayli xato) — 0. Jami 100 dan oshmaydi.
    Hisob `results.step_breakdown` bilan bir xil (talaba ko'rgan qadamlar yig'indisi = ball).
    """
    rows = step_breakdown(result, [(key, "", points) for key, points in steps])
    total: int = sum(row["score"] for row in rows)
    return min(total, 100)


def _valid_result(result: dict[str, Any], payload: dict[str, Any]) -> bool:
    """Runner natijasi sxemasi va so'rovga mosligi (#204).

    Har test fayli — (step, kind) — natijada kamida bir qator bilan, ortiqchasi yo'q. Bo'sh ro'yxat
    faqat launcher xatosida (`code_error`, 0 ball) mumkin.
    """
    tests = result.get("tests")
    if not (
        result.get("status") in ("ok", "code_error")
        and isinstance(tests, list)
        and all(
            isinstance(t, dict)
            and isinstance(t.get("step"), str)
            and t.get("kind") in (TestKind.VISIBLE, TestKind.HIDDEN)
            and isinstance(t.get("passed"), bool)
            and isinstance(t.get("name", ""), str)
            and isinstance(t.get("message", ""), str)
            and type(t.get("ms", 0)) is int
            for t in tests
        )
        and len(tests) <= MAX_RESULT_TESTS
    ):
        return False
    if not tests:
        return result["status"] == "code_error" or not payload["tests"]
    expected = {(t["step"], t["kind"]) for t in payload["tests"]}
    return {(t["step"], t["kind"]) for t in tests} == expected


def _finish(submission: Submission, **values: Any) -> bool:
    """Faqat o'zimiz egallagan urinishni yozamiz (boshqa worker qayta egallagan bo'lsa — yo'q)."""
    updated = Submission.objects.filter(
        pk=submission.pk, status=SubmissionStatus.RUNNING, attempts=submission.attempts
    ).update(finished_at=timezone.now(), **values)
    return updated == 1


def _log(event: str, submission: Submission, started: float, **fields: Any) -> None:
    logger.info(
        event,
        extra={
            "event": event,
            "submission_id": submission.pk,
            "attempt": submission.attempts,
            "duration_ms": int((time.monotonic() - started) * 1000),
            **fields,
        },
    )


def grade(submission_id: int) -> str:
    """Bitta urinishni baholaydi. Natija: done | error | skipped. `RetryLater` — keyinroq."""
    submission = _claim(submission_id)
    if submission is not None:
        _notify_by_id(submission.pk)
        broadcast_positions()
    if submission is None:
        logger.info(
            "grading.skipped",
            extra={"event": "grading.skipped", "submission_id": submission_id},
        )
        return "skipped"
    if submission.status == SubmissionStatus.ERROR:  # urinishlar tugadi (#410)
        log_worker_lost(submission.pk, submission.attempts)
        return "error"
    started = time.monotonic()
    payload = build_payload(submission)
    try:
        result = get_sandbox().run(payload)
    except SandboxUnavailable as exc:
        busy = isinstance(exc, SandboxBusy) and submission.created_at > timezone.now() - BUSY_GRACE
        if not busy and submission.attempts >= MAX_ATTEMPTS:
            _finish(submission, status=SubmissionStatus.ERROR, error="sandbox_unavailable")
            _notify_by_id(submission.pk)
            logger.error(
                "grading.failed",
                extra={
                    "event": "grading.failed",
                    "submission_id": submission.pk,
                    "attempt": submission.attempts,
                    "reason": str(exc),
                },
            )
            return "error"
        # `requeued_at`: Celery retry (countdown) kutayotganda sweeper qayta yubormasin (#410).
        # #488: busy — urinish sanalmaydi (`attempts` qaytariladi; `_finish` fence'i keyingi
        # egallashda yana shu qiymatga oshadi).
        Submission.objects.filter(
            pk=submission.pk, status=SubmissionStatus.RUNNING, attempts=submission.attempts
        ).update(
            status=SubmissionStatus.QUEUED,
            requeued_at=timezone.now(),
            attempts=submission.attempts - 1 if busy else submission.attempts,
        )
        _notify_by_id(submission.pk)
        _log("grading.retry", submission, started, reason=str(exc), busy=busy)
        raise RetryLater(str(exc), busy=busy) from exc
    if not _valid_result(result, payload):
        # Runner `bad_input` yoki tushunarsiz javob — bizning xato; qayta urinish yordam bermaydi.
        _finish(submission, status=SubmissionStatus.ERROR, error="bad_result")
        _notify_by_id(submission.pk)
        logger.error(
            "grading.bad_result",
            extra={
                "event": "grading.bad_result",
                "submission_id": submission.pk,
                "runner_status": str(result.get("status"))[:32],
            },
        )
        return "error"
    steps = list(
        AssignmentStep.objects.filter(
            assignment_id=submission.student_assignment.assignment_id, kind=submission.kind
        )
        .order_by("order")
        .values_list("key", "points")
    )
    score = compute_score(result, steps)
    # ACC-07: kechikkan bo'lsa jarima (topshirish paytidagi foiz); mashq - ball bor, rasmiy emas.
    final = apply_late_penalty(score, submission.penalty_percent)
    done: dict[str, Any] = {
        "status": SubmissionStatus.DONE,
        "score": score,
        "final_score": final,
        "result": result,
    }
    if timed_out(result) and timeout_streak(submission):
        # #547: o'qituvchi halollik panelida ko'radi (ballga ta'sir yo'q).
        done["code_flags"] = sorted({*submission.code_flags, REPEATED_TIMEOUT})
    pool = submission.student_assignment.variant.questions
    # AGR-10: o'qituvchining ko'rib chiqishida tushunish savollari yo'q (javob — talaba endpoint'i).
    preview = submission.student_assignment.preview
    if submission.kind == WorkKind.LAB and len(pool) >= QUESTIONS_PER_ATTEMPT and not preview:
        # INT-02: har urinishga 2 ta savol (urinish raqamidan barqaror tanlov, javoblar serverda).
        rng = random.Random(submission.pk)  # noqa: S311 — xavfsizlik emas, xilma-xillik
        done["understanding"] = Understanding.PENDING
        done["questions"] = sorted(rng.sample(range(len(pool)), QUESTIONS_PER_ATTEMPT))
        # AGR-05 (#409): savollar nusxasi — daraja/kontent keyin o'zgarsa ham urinish o'zgarmaydi.
        done["question_snapshot"] = [
            {"text": pool[i]["text"], "options": pool[i]["options"], "answer": pool[i]["answer"]}
            for i in done["questions"]
        ]
    # GAM-01 (#576): XP natija bilan bitta tranzaksiyada (rasmiy bo'lmasa — `award_submission`
    # o'tkazib yuboradi).
    with transaction.atomic():
        finished = _finish(submission, **done)
        if finished:
            _award_xp(submission.pk)
    if finished:
        _notify_by_id(submission.pk)
        _log("grading.done", submission, started, score=score, runner_status=result["status"])
        if submission.kind == WorkKind.LAB and not preview:  # AGR-10: monitoring — faqat talaba
            transaction.on_commit(lambda: _publish_monitor(submission.pk))
    return "done"


def _award_xp(submission_id: int) -> None:
    """XP — ikkinchi darajali (ADR-0013): uning DB xatosi bahoni bekor qilmasin (savepoint).

    Yiqilsa — `xp.award_failed` log'i; `manage.py backfill_xp` keyin idempotent tiklaydi.
    """
    try:
        with transaction.atomic():
            xp.award_submission(submission_id, timezone.now())
    except DatabaseError:
        logger.exception(
            "xp.award_failed", extra={"event": "xp.award_failed", "submission_id": submission_id}
        )


def _publish_monitor(submission_id: int) -> None:
    """MON-01 (#436): baholash tugagach o'qituvchi paneliga talabaning yangi plitkasi.

    Monitoring — qo'shimcha kanal: xatosi baholash natijasini buzmaydi, lekin logda ko'rinadi.
    """
    from apps.monitoring import realtime  # monitoring -> grading.models; aylanma importsiz

    try:
        row = (
            Submission.objects.filter(pk=submission_id, student_assignment__preview=False)
            .values(
                "student_assignment__student_id",
                "student_assignment__assignment__course_id",
                "student_assignment__assignment__topic_code",
            )
            .first()
        )
        if row is None:
            return
        student_id = row["student_assignment__student_id"]
        course_id = row["student_assignment__assignment__course_id"]
        membership = (
            Membership.objects.approved()
            .filter(student_id=student_id, section__course_id=course_id)
            .select_related("section")
            .first()
        )
        topic = Topic.objects.filter(
            course_id=course_id, code=row["student_assignment__assignment__topic_code"]
        ).first()
        if membership is None or topic is None:
            return
        realtime.publish_student(membership.section, topic, student_id)
    except Exception:
        logger.exception(
            "grading.monitor_publish_failed",
            extra={"event": "grading.monitor_publish_failed", "submission_id": submission_id},
        )


def log_worker_lost(submission_id: int, attempts: int) -> None:
    """`error/worker_lost` (#410) logi — `grade()` va sweeper (`recovery`) uchun bitta shakl."""
    logger.error(
        "grading.failed",
        extra={
            "event": "grading.failed",
            "submission_id": submission_id,
            "attempt": attempts,
            "reason": WORKER_LOST,
        },
    )
