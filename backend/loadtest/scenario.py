"""Yuklama ssenariysining toza qismi (#318): yo'llar, so'rov tanalari va foizlik hisobi.

Locust'ga bog'liq emas — shuning uchun oddiy pytest bu yerdagi yo'llarni Django URL'lariga va
tanalarni haqiqiy serializer/validatorlarga qarshi tekshiradi (API o'zgarsa ssenariy jim
eskirmasin). Talaba kodi bu yerda bajarilmaydi — faqat matn sifatida yuboriladi (AGR-03).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

# seed_loadtest bilan bir xil (faqat lokal/staging; prod'da buyruq ishlamaydi).
LOAD_PASSWORD = "mlab-load-2026"  # noqa: S105  # gitleaks:allow
INSTRUCTOR_ID = "980000000000"
STUDENT_PREFIX = "98"  # 98 + 10 xonali tartib raqam — haqiqiy Hemis ID emas (CLAUDE.md 5.3)
DEFAULT_TOPIC = "M01"


def student_hemis_id(index: int) -> str:
    """1-asosli tartib raqamdan soxta Hemis ID (12 xona)."""
    if index < 1:
        raise ValueError("index 1 dan boshlanadi")
    return f"{STUDENT_PREFIX}{index:010d}"


def student_full_name(index: int) -> str:
    return f"Yuklama Talaba {index}"


def is_tile_for(message: dict[str, Any], topic: str, full_name: str) -> bool:
    """NFR-04 zondi: o'qituvchi soketidagi xabar shu talabaning yangi plitkasimi."""
    tile = message.get("tile") or {}
    student = tile.get("student") or {}
    return (
        message.get("type") == "monitor.tile"
        and message.get("topic") == topic
        and student.get("full_name") == full_name
    )


# Talabaning bir darsdagi yo'li (SRS 9: kirish → laboratoriya → tekshirish/topshirish → monitoring).
CSRF = "/api/auth/csrf"
LOGIN = "/api/auth/login"
ME = "/api/auth/me"
TOPICS = "/api/course/topics"
LAB_PROGRESS = "/api/me/labs/progress"
SCORE = "/api/me/score"


def lecture(topic: str) -> str:
    return f"/api/course/topics/{topic}/lecture"


def lab_work(topic: str) -> str:
    return f"/api/labs/{topic}/work"


def lab_assignment(topic: str) -> str:
    return f"/api/labs/{topic}/assignment"


def lab_activity(topic: str) -> str:
    return f"/api/labs/{topic}/activity"


def lab_submissions(topic: str) -> str:
    return f"/api/labs/{topic}/submissions"


def submission(submission_id: int) -> str:
    return f"/api/submissions/{submission_id}"


def section_monitoring(section_id: int) -> str:
    return f"/api/sections/{section_id}/monitoring"


def monitoring_ws(section_id: int) -> str:
    return f"/ws/sections/{section_id}/monitoring"


def login_body(hemis_id: str) -> dict[str, str]:
    return {"hemis_id": hemis_id, "password": LOAD_PASSWORD}


def notebook_body(version: int, edit: int) -> dict[str, Any]:
    """Avtosaqlash tanasi: har saqlashda kod biroz o'zgaradi (haqiqiy yozishga o'xshash)."""
    return {
        "version": version,
        "notebook": {
            "format": 1,
            "cells": [
                {"id": "intro", "type": "markdown", "source": "# Yuklama sinovi"},
                {"id": "c1", "type": "code", "source": f"x = {edit}\nprint(x * 2)\n"},
            ],
        },
    }


def activity_body(step: str | None = None, *, ok: bool = False) -> dict[str, Any]:
    body: dict[str, Any] = {"ok": ok}
    if step:
        body["step"] = step
    return body


SUBMIT_CODE = "def solve(*args, **kwargs):\n    return None\n"


def submit_body() -> dict[str, str]:
    return {"code": SUBMIT_CODE}


FINAL_STATUSES = frozenset({"done", "error"})


def percentile(values: Sequence[float], pct: float) -> float:
    """Eng yaqin daraja usuli (nearest-rank) — Locust hisobotidagi p95 bilan mos."""
    if not values:
        raise ValueError("bo'sh ro'yxat")
    if not 0 < pct <= 100:
        raise ValueError("pct (0, 100] oralig'ida")
    ordered = sorted(values)
    rank = math.ceil(pct / 100 * len(ordered))
    return ordered[rank - 1]
