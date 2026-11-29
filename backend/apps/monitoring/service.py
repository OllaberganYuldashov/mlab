"""Talaba holatini yangilash (MON-02, MON-06): heartbeat, qadam va xato bitta funksiyada.

Vaqt — server soati (mijoz vaqtiga ishonilmaydi). Yozuv qator qulfi ostida yangilanadi: bir
vaqtdagi ikki hodisa (masalan, ikki tab) xatolar sonini yo'qotmaydi. Qayta yuborilgan heartbeat
zararsiz; qayta yuborilgan xato hisoblagichni oshiradi — bu faqat rangga ta'sir qiladi.
"""

from __future__ import annotations

from datetime import datetime

from django.db import transaction
from django.utils import timezone

from apps.monitoring.models import ERROR_MAX_LENGTH, LiveStatus

# PositiveSmallIntegerField chegarasi; rang uchun 3 dan ortig'i farq qilmaydi.
ERRORS_CAP = 32767


def record(
    student_id: int,
    section_id: int,
    topic_id: int,
    *,
    step: str | None = None,
    error: str | None = None,
    now: datetime | None = None,
) -> LiveStatus:
    at = now or timezone.now()
    with transaction.atomic():
        LiveStatus.objects.get_or_create(
            student_id=student_id, section_id=section_id, topic_id=topic_id
        )
        status = LiveStatus.objects.select_for_update().get(
            student_id=student_id, section_id=section_id, topic_id=topic_id
        )
        status.last_seen = at
        if step and step != status.step:
            status.step, status.step_since, status.errors_on_step = step, at, 0
        if error:
            status.last_error = error[:ERROR_MAX_LENGTH]
            status.errors_on_step = min(status.errors_on_step + 1, ERRORS_CAP)
        status.save()
    return status
