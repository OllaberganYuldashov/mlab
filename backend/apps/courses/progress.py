"""Ma'ruza progressi (CNT-12, #570): talaba qaysi qadamgacha yetgani — monoton, idempotent.

Qayta yuborilgan yoki orqadagi qadam progressni kamaytirmaydi; oxirgi qadam `completed_at` ni bir
marta qo'yadi. Yozuv qator qulfi ostida (ikki tab bir vaqtda yozsa ham eng kattasi qoladi).
"""

from __future__ import annotations

from datetime import datetime

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.courses.models import LectureProgress, Topic


def record_lecture_step(
    student: User, topic: Topic, step: int, *, total: int, now: datetime | None = None
) -> LectureProgress:
    """`1 <= step <= total` — chaqiruvchi tekshiradi."""
    at = now or timezone.now()
    with transaction.atomic():
        LectureProgress.objects.get_or_create(student=student, topic=topic)
        row = LectureProgress.objects.select_for_update().get(student=student, topic=topic)
        row.max_step = max(row.max_step, step)
        if row.completed_at is None and row.max_step >= total:
            row.completed_at = at
        row.save()
    return row
