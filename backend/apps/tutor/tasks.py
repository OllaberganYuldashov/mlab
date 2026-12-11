"""AI-06 (#552): AI murojaatlarini saqlash muddati (SRS 7: 6 oy) o'tgach o'chirish."""

from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from apps.tutor.models import TutorRequest

PURGE_BATCH = 1000


@shared_task
def purge_old_tutor_requests() -> int:
    """`AI_RETENTION_DAYS` dan eski murojaatlarni partiyalab o'chiradi (idempotent).

    Kichik partiyalar: birinchi ishga tushishda jadval uzoq qulflanmasin.
    """
    cutoff = timezone.now() - timedelta(days=int(settings.AI_RETENTION_DAYS))
    old = TutorRequest.objects.filter(created_at__lt=cutoff)
    total = 0
    while ids := list(old.order_by("pk").values_list("pk", flat=True)[:PURGE_BATCH]):
        TutorRequest.objects.filter(pk__in=ids).delete()
        total += len(ids)
    return total
