"""Baholash navbati (I3-06; AGR-02, AGR-04, AGR-06; ADR-0007).

Oqim: `enqueue()` yozuvni yaratadi va tranzaksiya commit bo'lgach Celery vazifasini qo'yadi →
`grade()` (worker'da) yozuvni qulf ostida "egallaydi", sandbox'ni chaqiradi, natijani yozadi.

Idempotentlik: vazifa bir necha marta yetkazilsa ham (acks_late, worker o'ldi, sweeper) yozuv
faqat `queued` (yoki osilib qolgan `running`) bo'lsa egallanadi; natija faqat o'sha egallashning
`attempts` raqami mos kelsa yoziladi — ikki worker bir yozuvni ikki marta baholamaydi.

Qayta urinish faqat infratuzilma xatosida (`SandboxUnavailable`), `MAX_ATTEMPTS` gacha, eksponensial
kutish va jitter bilan (vazifada). Talaba kodi xatosi — oddiy natija (0 ball), qayta urinilmaydi.
Commit va navbatga qo'yish orasida broker yiqilsa — `requeue_stale()` (davriy) qayta qo'yadi
(bir yozuv `REQUEUE_INTERVAL` da bir marta). Worker `MAX_ATTEMPTS` marta o'lsa —
`error/worker_lost` (#410).
"""

from __future__ import annotations

import logging
import math
import random
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from functools import partial
from typing import Any, NamedTuple

from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Count, Q
from django.utils import timezone

from apps.courses.models import Topic
from apps.gamification import service as xp
from apps.grading.code_flags import REPEATED_TIMEOUT, code_flags
from apps.grading.models import (
    AssignmentStep,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    TestFile,
    TestKind,
    Understanding,
    WorkKind,
)
from apps.grading.results import step_breakdown
from apps.grading.sandbox import SandboxBusy, SandboxUnavailable, get_sandbox
from apps.sections.models import Membership
from apps.sections.policy import apply_late_penalty
from apps.sections.realtime import user_event

logger = logging.getLogger("mlab.grading")

MAX_ATTEMPTS = 3
QUESTIONS_PER_ATTEMPT = 2  # INT-02
POSITIONS_BROADCAST_LIMIT = 200  # navbat bundan uzun bo'lsa, qolganlar o'rnini API'dan oladi
TIME_LIMIT = 10  # s: talaba kodi va har test uchun (runner ichida)
# #547 (S-06): butun topshiriq (kod + barcha testlar) — runner shundan keyin to'xtatadi. Launcher
# slotlari 2 ta: bitta urinish slotni 60 s band qilmasin. Kontent yechimlari shunga sig'adi
# (`check_lab_solutions` eng sekin urinishni chiqaradi).
GRADING_BUDGET = 25
# #547: ketma-ket shuncha urinishda vaqt tugasa — keyingi topshirish COOLDOWN dan keyin.
TIMEOUT_STREAK = 2
COOLDOWN = timedelta(seconds=60)
# Celery `task_time_limit` (110 s) dan uzoq "running" — worker o'lgan; qayta egallash mumkin.
STALE_RUNNING = timedelta(seconds=180)
# Shuncha vaqt "queued" turgan yozuv navbatga yetib bormagan bo'lishi mumkin (broker yiqilgan).
STALE_QUEUED = timedelta(minutes=2)
# #410: bir yozuv shundan tez-tez qayta yuborilmaydi. Navbat tabiiy uzaysa (30 talaba birga,
# concurrency=2) har daqiqada Redis'ga bir xil vazifalar to'planmasin.
REQUEUE_INTERVAL = timedelta(minutes=10)
# #488: launcher "busy" (slotlar band) shu vaqtgacha urinish sanalmaydi — vaqtinchalik ortiqcha
# yuklama doimiy `sandbox_unavailable` ga aylanmasin. Undan keyin oddiy xato kabi (cheksiz emas).
BUSY_GRACE = timedelta(minutes=15)


WORKER_LOST = "worker_lost"  # `Submission.error`: worker MAX_ATTEMPTS marta o'ldi (#410)


class RetryLater(Exception):
    """Infratuzilma xatosi: vazifa keyinroq qayta urinsin (yozuv `queued` ga qaytarildi).

    `busy` — launcher band edi va urinish sanalmadi (#488): Celery ko'proq qayta urinadi.
    """

    def __init__(self, message: str, *, busy: bool = False) -> None:
        super().__init__(message)
        self.busy = busy


def _dispatch(submission_id: int) -> None:
    from apps.grading.tasks import grade_submission

    grade_submission.delay(submission_id)


class SubmissionPending(Exception):
    """Shu topshiriqda navbatda yoki tekshirilayotgan urinish bor (bir vaqtda bittasi)."""


class SubmissionCooldown(Exception):
    """#547: talabaning oxirgi urinishlarida ketma-ket vaqt tugadi — `retry_after` soniya kutadi."""

    def __init__(self, retry_after: int) -> None:
        super().__init__(f"cooldown {retry_after} s")
        self.retry_after = retry_after


def timed_out(result: Any) -> bool:
    """Runner yoki launcher natijasida vaqt tugaganmi (`timed_out`, #547)."""
    return isinstance(result, dict) and result.get("timed_out") is True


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
    send = dispatch or _dispatch
    transaction.on_commit(lambda: send(submission.pk))
    notify(submission, record.student_id)
    logger.info(
        "grading.queued",
        extra={"event": "grading.queued", "submission_id": submission.pk, **queue_depth()},
    )
    return submission


def queue_depth() -> dict[str, int]:
    """AGR-04 kuzatuvi: navbatdagi va tekshirilayotgan yozuvlar soni (qisman indeks bo'yicha)."""
    counts = Submission.objects.filter(
        status__in=[SubmissionStatus.QUEUED, SubmissionStatus.RUNNING]
    ).aggregate(
        queued=Count("pk", filter=Q(status=SubmissionStatus.QUEUED)),
        running=Count("pk", filter=Q(status=SubmissionStatus.RUNNING)),
    )
    return {"queued": counts["queued"], "running": counts["running"]}


def position(submission: Submission) -> int:
    """Navbatdagi o'rin: 1 — keyingisi; 0 — tekshirilmoqda yoki tugagan (FIFO, created_at)."""
    if submission.status != SubmissionStatus.QUEUED:
        return 0
    ahead = Submission.objects.filter(
        status=SubmissionStatus.QUEUED, created_at__lt=submission.created_at
    ).count()
    return ahead + 1


def status_payload(submission: Submission, place: int | None = None) -> dict[str, Any]:
    """WebSocket va API uchun umumiy shakl (yashirin test natijasi bu yerda yo'q)."""
    return {
        "id": submission.pk,
        "status": submission.status,
        "position": position(submission) if place is None else place,
        "policy": submission.policy,
        "score": submission.score,
        "final_score": (None if submission.final_score is None else str(submission.final_score)),
        "understanding": submission.understanding,
    }


def notify(submission: Submission, student_id: int) -> None:
    user_event(student_id, {"type": "submission.status", **status_payload(submission)})


def _notify_by_id(submission_id: int) -> None:
    submission = (
        Submission.objects.select_related("student_assignment").filter(pk=submission_id).first()
    )
    if submission is not None:
        notify(submission, submission.student_assignment.student_id)


def broadcast_positions() -> None:
    """Navbat siljidi: navbatdagilarga yangi o'rin (bitta so'rov, ko'pi bilan LIMIT ta xabar)."""
    queued = Submission.objects.filter(status=SubmissionStatus.QUEUED).order_by("created_at")
    rows = queued.select_related("student_assignment")[:POSITIONS_BROADCAST_LIMIT]
    for place, submission in enumerate(rows, start=1):
        user_event(
            submission.student_assignment.student_id,
            {"type": "submission.status", **status_payload(submission, place)},
        )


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


# Bitta urinish natijasidagi test qatorlari (#204: soxta qatorlar bilan to'ldirishga qarshi).
MAX_RESULT_TESTS = 500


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
        _log_worker_lost(submission.pk, submission.attempts)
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
    if timed_out(result) and _timeout_streak(submission):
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


def _timeout_streak(submission: Submission) -> bool:
    """Shu urinish bilan ketma-ket `TIMEOUT_STREAK` ta vaqt tugashi bo'ldimi."""
    student_id = submission.student_assignment.student_id
    previous = _recent_timeouts(student_id, exclude=submission.pk)[: TIMEOUT_STREAK - 1]
    return len(previous) == TIMEOUT_STREAK - 1 and all(flag for flag, _ in previous)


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


def _log_worker_lost(submission_id: int, attempts: int) -> None:
    logger.error(
        "grading.failed",
        extra={
            "event": "grading.failed",
            "submission_id": submission_id,
            "attempt": attempts,
            "reason": WORKER_LOST,
        },
    )


def requeue_stale(
    dispatch: Callable[[int], None] = _dispatch,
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
            _log_worker_lost(pk, attempts)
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


class NotAwaitingAnswers(Exception):
    """Urinish baholanmagan yoki savollarga allaqachon javob berilgan."""


def halve_score(score: Decimal) -> Decimal:
    """INT-02: noto'g'ri javobda yakuniy ball yarmiga kamayadi (2 xona, 0.005 yuqoriga)."""
    return (score / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def answer(submission_id: int, student_id: int, answers: list[int]) -> Submission:
    """INT-02: tushunish savollariga javob (bir marta). Biri noto'g'ri — ball 50 bilan cheklanadi.

    Javobsiz urinish rasmiy hisoblanmaydi (eng yuqori ball, challenge, daraja qoidasi) — `results`.
    `ValueError` — javoblar shakli noto'g'ri; `Submission.DoesNotExist` — begona yoki yo'q.
    """
    with transaction.atomic():
        submission = (
            Submission.objects.select_for_update(of=("self",))
            .select_related("student_assignment__variant")
            .get(pk=submission_id, student_assignment__student_id=student_id)
        )
        if (
            submission.status != SubmissionStatus.DONE
            or submission.understanding != Understanding.PENDING
        ):
            raise NotAwaitingAnswers
        chosen = submission.asked_questions()
        if chosen is None:  # #409 dan oldingi yozuv, variant almashgan — savol tiklanmaydi
            raise NotAwaitingAnswers
        if len(answers) != len(chosen) or not all(
            type(a) is int and 0 <= a < len(q["options"])
            for a, q in zip(answers, chosen, strict=True)
        ):
            raise ValueError("javoblar")
        correct = all(a == q["answer"] for a, q in zip(answers, chosen, strict=True))
        submission.understanding = Understanding.PASSED if correct else Understanding.FAILED
        submission.answers = answers
        submission.answered_at = timezone.now()
        fields = ["understanding", "answers", "answered_at"]
        if not correct and submission.final_score is not None:
            submission.final_score = halve_score(submission.final_score)
            fields.append("final_score")
        submission.save(update_fields=fields)
        xp.award_submission(submission.pk, submission.answered_at)  # GAM-01: endi rasmiy
    notify(submission, student_id)
    logger.info(
        "grading.understanding",
        extra={
            "event": "grading.understanding",
            "submission_id": submission.pk,
            "passed": correct,
        },
    )
    return submission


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
    send = dispatch or _dispatch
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
