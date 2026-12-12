"""Talaba holatini yangilash (MON-02, MON-06): heartbeat, qadam va xato bitta funksiyada.

Vaqt — server soati (mijoz vaqtiga ishonilmaydi). Yozuv qator qulfi ostida yangilanadi: bir
vaqtdagi ikki hodisa (masalan, ikki tab) xatolar sonini yo'qotmaydi. Qayta yuborilgan heartbeat
zararsiz; qayta yuborilgan xato hisoblagichni oshiradi — bu faqat rangga ta'sir qiladi.
"""

from __future__ import annotations

from datetime import datetime

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.monitoring.models import ERROR_MAX_LENGTH, LiveStatus

# PositiveSmallIntegerField chegarasi; rang uchun 3 dan ortig'i farq qilmaydi.
ERRORS_CAP = 32767


def _locked(student_id: int, section_id: int, topic_id: int) -> LiveStatus:
    """Shu talaba x guruh x mavzu yozuvi qator qulfi ostida (tranzaksiya ichida chaqiriladi)."""
    LiveStatus.objects.get_or_create(
        student_id=student_id, section_id=section_id, topic_id=topic_id
    )
    return LiveStatus.objects.select_for_update().get(
        student_id=student_id, section_id=section_id, topic_id=topic_id
    )


def record(
    student_id: int,
    section_id: int,
    topic_id: int,
    *,
    step: str | None = None,
    error: str | None = None,
    ok: bool = False,
    now: datetime | None = None,
) -> LiveStatus:
    """`ok` — oxirgi ishga tushirish xatosiz (#565): plitkadagi "oxirgi xato" tozalanadi.

    Xato sanagichi qadamga bog'liq qoladi (takroriy xatolar sariq rangi). Bir so'rovda `error`
    ham bo'lsa — xato ustun.
    """
    at = now or timezone.now()
    with transaction.atomic():
        status = _locked(student_id, section_id, topic_id)
        status.last_seen = at
        if step and step != status.step:
            status.step, status.step_since, status.errors_on_step = step, at, 0
        if error:
            status.last_error = error[:ERROR_MAX_LENGTH]
            status.errors_on_step = min(status.errors_on_step + 1, ERRORS_CAP)
        elif ok:
            status.last_error = ""
        status.save()
    return status


# MON-04: "Qo'l ko'tarish". Uchala amal ham idempotent: takroriy bosish yoki qayta yuborilgan
# so'rov holatni o'zgartirmaydi. Takroriy so'rov navbatdagi o'rinni (birinchi vaqtni) saqlaydi.


def request_help(
    student_id: int, section_id: int, topic_id: int, *, now: datetime | None = None
) -> LiveStatus:
    at = now or timezone.now()
    with transaction.atomic():
        status = _locked(student_id, section_id, topic_id)
        if status.help_requested_at is None:
            status.help_requested_at, status.help_seen_at = at, None
            status.last_seen = at
            status.save(update_fields=["help_requested_at", "help_seen_at", "last_seen"])
    return status


def cancel_help(student_id: int, section_id: int, topic_id: int) -> LiveStatus | None:
    with transaction.atomic():
        status = (
            LiveStatus.objects.select_for_update()
            .filter(student_id=student_id, section_id=section_id, topic_id=topic_id)
            .first()
        )
        if status is not None and status.help_requested_at is not None:
            status.help_requested_at = None
            status.save(update_fields=["help_requested_at"])
    return status


def mark_help_seen(
    student_id: int, section_id: int, topic_id: int, *, now: datetime | None = None
) -> LiveStatus | None:
    """O'qituvchi yordam berdi: so'rov navbatdan chiqadi, talaba "ko'rildi" belgisini ko'radi."""
    with transaction.atomic():
        status = (
            LiveStatus.objects.select_for_update()
            .filter(student_id=student_id, section_id=section_id, topic_id=topic_id)
            .first()
        )
        if status is not None and status.help_requested_at is not None:
            status.help_requested_at, status.help_seen_at = None, now or timezone.now()
            status.save(update_fields=["help_requested_at", "help_seen_at"])
    return status


def count_ai_request(student_id: int, section_id: int, topic_id: int) -> None:
    """MON-02: plitkadagi AI murojaatlari soni (AI-06 logi bilan birga, #230). Atomar +1."""
    LiveStatus.objects.get_or_create(
        student_id=student_id, section_id=section_id, topic_id=topic_id
    )
    LiveStatus.objects.filter(
        student_id=student_id, section_id=section_id, topic_id=topic_id
    ).update(ai_requests=F("ai_requests") + 1)
