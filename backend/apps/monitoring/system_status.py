"""Tizim holati (ADM-03; I5-16, #315): super admin uchun bitta sahifada asosiy ko'rsatkichlar.

Kartochkalar: xizmatlar (DB, Redis — `/readyz` bilan bir xil), baholash navbati (AGR-04), sandbox
launcher (`/healthz`), AI kunlik limiti (AI-05), disk. Har biri `status`: ok | warn | fail.

Maxfiylik (NFR-11): javobda faqat raqam va holat — launcher URL, Redis/DB manzili, xato matni
chiqmaydi (xato turi faqat logga). Har tekshiruv o'z vaqt chegarasi bilan; biri osilsa ham sahifa
qaytadi. Chegaralar (warn/fail) — shu fayldagi konstantalar, sababi izohda.
"""

from __future__ import annotations

import logging
import shutil
from datetime import datetime
from typing import Any

from django.conf import settings
from django.db.models import Count, Max, Min, Q
from django.utils import timezone

from apps.grading import service as grading
from apps.grading.models import Submission, SubmissionStatus
from apps.grading.sandbox import SandboxUnavailable, get_sandbox
from apps.tutor import quota
from apps.tutor.models import TutorQuota
from config import observability
from config.api import api_datetime

logger = logging.getLogger("mlab.system_status")

# Navbat: 2 ta parallel konteyner (ADR-0007), bitta tekshiruv ~5-60 s. 20 ta kutayotgan yoki
# 2 daqiqa (requeue chegarasi — STALE_QUEUED) kutish — sariq; 10 daqiqa — worker ishlamayapti.
QUEUE_WARN_LENGTH = 20
QUEUE_WARN_SECONDS = 120
QUEUE_FAIL_SECONDS = 600
# AI: umumiy kunlik limitning 80% i — sariq (dars oxirigacha yetmasligi mumkin), 100% — qizil.
AI_WARN_PERCENT = 80
# Disk: 15% dan kam — sariq (zaxira va loglar uchun joy), 5% dan kam — qizil.
DISK_WARN_PERCENT = 15
DISK_FAIL_PERCENT = 5


def queue_card(depth: dict[str, int], oldest_seconds: int | None) -> dict[str, Any]:
    status = "ok"
    if oldest_seconds is not None and oldest_seconds >= QUEUE_FAIL_SECONDS:
        status = "fail"
    elif depth["queued"] >= QUEUE_WARN_LENGTH or (
        oldest_seconds is not None and oldest_seconds >= QUEUE_WARN_SECONDS
    ):
        status = "warn"
    return {"status": status, **depth, "oldest_queued_seconds": oldest_seconds}


def _log_failure(check: str, exc: Exception) -> None:
    logger.warning(
        "system_status.check_failed",
        extra={"event": "system_status.check_failed", "check": check, "error": type(exc).__name__},
    )


def queue_status(now: datetime) -> dict[str, Any]:
    try:
        oldest = Submission.objects.filter(status=SubmissionStatus.QUEUED).aggregate(
            oldest=Min("created_at")
        )["oldest"]
        seconds = int((now - oldest).total_seconds()) if oldest else None
        return queue_card(grading.queue_depth(), seconds)
    except Exception as exc:
        _log_failure("queue", exc)
        return {"status": "fail", "queued": 0, "running": 0, "oldest_queued_seconds": None}


def sandbox_status() -> dict[str, Any]:
    backend = str(settings.SANDBOX_BACKEND)
    try:
        healthy = get_sandbox().health()
    except SandboxUnavailable:  # URL sozlanmagan — sababi javobga chiqmaydi
        healthy = False
    except Exception as exc:
        _log_failure("sandbox", exc)
        healthy = False
    return {"status": "ok" if healthy else "fail", "backend": backend}


def ai_status(used: int, limit: int) -> str:
    if used >= limit:
        return "fail"
    if used * 100 >= limit * AI_WARN_PERCENT:
        return "warn"
    return "ok"


def _ai(now: datetime) -> dict[str, Any]:
    day = quota.tashkent_day(now)
    per_student = int(settings.AI_DAILY_LIMIT_PER_STUDENT)
    limit = int(settings.AI_DAILY_LIMIT_TOTAL)
    provider = str(settings.AI_PROVIDER)
    try:
        stats = TutorQuota.objects.filter(day=day).aggregate(
            total_used=Max("used", filter=Q(student__isnull=True)),
            at_limit=Count("pk", filter=Q(student__isnull=False, used__gte=per_student)),
        )
        used = stats["total_used"] or 0
        return {
            "status": ai_status(used, limit),
            "provider": provider,
            "used_today": used,
            "limit_today": limit,
            "student_limit": per_student,
            "students_at_limit": stats["at_limit"],
        }
    except Exception as exc:
        _log_failure("ai", exc)
        return {
            "status": "fail",
            "provider": provider,
            "used_today": 0,
            "limit_today": limit,
            "student_limit": per_student,
            "students_at_limit": 0,
        }


def disk_card(total: int, free: int) -> dict[str, Any]:
    percent = round(free * 100 / total) if total else 0
    status = "ok"
    if percent < DISK_FAIL_PERCENT:
        status = "fail"
    elif percent < DISK_WARN_PERCENT:
        status = "warn"
    return {"status": status, "total_bytes": total, "free_bytes": free, "free_percent": percent}


def disk_status() -> dict[str, Any]:
    try:
        usage = shutil.disk_usage(settings.BASE_DIR)
        return disk_card(usage.total, usage.free)
    except Exception as exc:
        _log_failure("disk", exc)
        return {"status": "fail", "total_bytes": 0, "free_bytes": 0, "free_percent": 0}


def collect(now: datetime | None = None) -> dict[str, Any]:
    at = now or timezone.now()
    return {
        "checked_at": api_datetime(at),
        "services": observability.readiness(),
        "queue": queue_status(at),
        "sandbox": sandbox_status(),
        "ai": _ai(at),
        "disk": disk_status(),
    }
