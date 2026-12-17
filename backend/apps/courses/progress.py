"""Ma'ruza progressi (CNT-12, #570): talaba qaysi qadamgacha yetgani — monoton, idempotent.

Qayta yuborilgan yoki orqadagi qadam progressni kamaytirmaydi; oxirgi qadam `completed_at` ni bir
marta qo'yadi. Yozuv qator qulfi ostida (ikki tab bir vaqtda yozsa ham eng kattasi qoladi).
GAM-01 (#576): `completed_at` qo'yilgan tranzaksiyada XP hodisasi ham yoziladi (ADR-0013).
"""

from __future__ import annotations

from datetime import datetime

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.courses.models import LectureProgress, Topic
from apps.gamification import service as xp


def record_lecture_step(
    student: User, topic: Topic, step: int, *, total: int, now: datetime | None = None
) -> LectureProgress:
    """`1 <= step <= total` — chaqiruvchi tekshiradi."""
    at = now or timezone.now()
    with transaction.atomic():
        LectureProgress.objects.get_or_create(student=student, topic=topic)
        row = LectureProgress.objects.select_for_update().get(student=student, topic=topic)
        row.max_step = max(row.max_step, step)
        completed_now = row.completed_at is None and row.max_step >= total
        if completed_now:
            row.completed_at = at
        row.save()
        if completed_now:
            xp.award_lecture(student.pk, topic.pk, at)
    return row
