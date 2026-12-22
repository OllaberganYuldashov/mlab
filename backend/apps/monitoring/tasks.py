"""RPT-03 (#312): faollik jurnalini saqlash muddati (SRS 7: 12 oy) o'tgach o'chirish."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from celery import shared_task
from django.conf import settings
from django.db.models import QuerySet
from django.utils import timezone

from apps.monitoring.models import ActiveTime, ActivityEvent, UserSession

PURGE_BATCH = 5000


@shared_task
def purge_old_activity() -> dict[str, int]:
    """`ACTIVITY_RETENTION_DAYS` dan eski hodisa, sessiya va faol vaqtni o'chiradi (idempotent)."""
    cutoff = timezone.now() - timedelta(days=int(settings.ACTIVITY_RETENTION_DAYS))
    events = _delete_in_batches(ActivityEvent.objects.filter(at__lt=cutoff))
    sessions = _delete_in_batches(UserSession.objects.filter(last_seen_at__lt=cutoff))
    active = _delete_in_batches(ActiveTime.objects.filter(day__lt=timezone.localdate(cutoff)))
    return {"sessions": sessions, "events": events, "active_times": active}


def _delete_in_batches(qs: QuerySet[Any]) -> int:
    """Kichik partiyalar: birinchi ishga tushishda katta jadval uzoq qulflanmasin."""
    total = 0
    while ids := list(qs.values_list("pk", flat=True)[:PURGE_BATCH]):
        qs.model.objects.filter(pk__in=ids).delete()
        total += len(ids)
    return total


@shared_task
def check_alerts() -> list[str]:
    """NFR-17 (#551): beat har daqiqada — chegaradan oshsa egasiga email (`monitoring.alerts`)."""
    from apps.monitoring import alerts

    return alerts.check_and_notify()
