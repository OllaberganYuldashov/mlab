"""RPT-03 (#312): faollik jurnalini saqlash muddati (SRS 7: 12 oy) o'tgach o'chirish."""

from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from apps.monitoring.models import ActivityEvent, UserSession


@shared_task
def purge_old_activity() -> dict[str, int]:
    """`ACTIVITY_RETENTION_DAYS` dan eski hodisa va sessiyalarni o'chiradi (idempotent)."""
    cutoff = timezone.now() - timedelta(days=int(settings.ACTIVITY_RETENTION_DAYS))
    events, _ = ActivityEvent.objects.filter(at__lt=cutoff).delete()
    sessions, _ = UserSession.objects.filter(last_seen_at__lt=cutoff).delete()
    return {"sessions": sessions, "events": events}
