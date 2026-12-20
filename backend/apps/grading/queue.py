"""Baholash navbati: chegaralar, holat va talabaga xabarlar (AGR-04; ADR-0007, #675).

Bu yerda faqat umumiy qism: konstantalar, Celery vazifasini qo'yish (`_dispatch`), navbat
chuqurligi va o'rni, WebSocket xabari. Oqim — `submit` (yaratish), `worker` (baholash),
`recovery` (sweeper va qayta baholash), `understanding` (INT-02). Ommaviy kirish — `service`.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.db.models import Count, Q

from apps.grading.models import Submission, SubmissionStatus
from apps.sections.realtime import user_event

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


def _dispatch(submission_id: int) -> None:
    """Celery vazifasi. Chaqiruvchilar `queue._dispatch` orqali (testda almashtiriladi)."""
    from apps.grading.tasks import grade_submission

    grade_submission.delay(submission_id)


def timed_out(result: Any) -> bool:
    """Runner yoki launcher natijasida vaqt tugaganmi (`timed_out`, #547)."""
    return isinstance(result, dict) and result.get("timed_out") is True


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
