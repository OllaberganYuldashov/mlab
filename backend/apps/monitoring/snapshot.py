"""O'qituvchi paneli plitkalari (MON-01, MON-02): guruh x mavzu bo'yicha talabalar holati.

So'rovlar soni talabalar soniga bog'liq emas (N+1 yo'q): a'zolar, jonli holatlar va topshiriq
yozuvlari (urinishlar soni va rasmiy baholangan urinish bormi — annotatsiya), ochilgan
maslahatlar — 4 ta so'rov.
Natija faqat JSON turlari (vaqt — ISO satr): Channels xabari (msgpack) va REST javobi bir xil.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from datetime import datetime
from typing import Any

from django.db.models import Count, Exists, OuterRef

from apps.courses.models import Topic
from apps.grading.models import (
    HintUse,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    WorkKind,
)
from apps.monitoring.colors import tile_color
from apps.monitoring.models import LiveStatus
from apps.sections.models import Membership, Section
from config.api import api_datetime


def _iso(value: datetime | None) -> str | None:
    return api_datetime(value)


def tiles(
    section: Section,
    topic: Topic,
    now: datetime,
    student_ids: Iterable[int] | None = None,
) -> list[dict[str, Any]]:
    members = (
        Membership.objects.approved()
        .filter(section=section)
        .select_related("student")
        .only("student__id", "student__full_name")
        .order_by("student__full_name", "student_id")
    )
    if student_ids is not None:
        members = members.filter(student_id__in=list(student_ids))
    students = [m.student for m in members]
    ids = [s.pk for s in students]
    live = {
        s.student_id: s
        for s in LiveStatus.objects.filter(section=section, topic=topic, student_id__in=ids)
    }
    official_done = Submission.objects.filter(
        student_assignment=OuterRef("pk"), status=SubmissionStatus.DONE
    ).exclude(policy=SubmissionPolicy.PRACTICE)
    records = {
        r.student_id: r
        for r in StudentAssignment.objects.filter(
            student_id__in=ids,
            assignment__course_id=section.course_id,
            assignment__topic_code=topic.code,
            preview=False,  # AGR-10: o'qituvchining ko'rib chiqishi plitkada yo'q
        )
        .select_related("variant")
        .only("student_id", "level", "variant__number")
        .annotate(attempts=Count("submissions"), submitted=Exists(official_done))
    }
    # LAB-13: (talaba, qadam) bo'yicha ochilgan maslahatlar soni.
    hints: Counter[tuple[int, str]] = Counter(
        HintUse.objects.filter(
            student_assignment__in=[r.pk for r in records.values()], kind=WorkKind.LAB
        ).values_list("student_assignment__student_id", "step_key")
    )
    result = []
    for student in students:
        status = live.get(student.pk)
        record = records.get(student.pk)
        submitted = bool(record and record.submitted)
        result.append(
            {
                "student": {"id": student.pk, "full_name": student.full_name},
                "color": tile_color(status, submitted=submitted, now=now).value,
                "step": status.step if status else "",
                "step_since": _iso(status.step_since) if status else None,
                "errors_on_step": status.errors_on_step if status else 0,
                "last_error": status.last_error if status else "",
                "ai_requests": status.ai_requests if status else 0,
                "hints_used": hints[(student.pk, status.step)] if status else 0,
                "last_seen": _iso(status.last_seen) if status else None,
                "help_requested_at": _iso(status.help_requested_at) if status else None,
                "level": record.level if record else None,
                "variant": record.variant.number if record else None,
                "attempts": record.attempts if record else 0,
                "submitted": submitted,
            }
        )
    return result
