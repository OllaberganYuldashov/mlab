"""Onlayn holat va joriy faoliyat (MON-09, MON-10; #569).

- Talaba heartbeat'i (`POST /api/me/presence`, har sahifadan; laboratoriyada `kind=lab`) `touch` ni
  chaqiradi: talaba bo'yicha bitta qator qulf ostida yangilanadi, vaqt — server soati.
- Onlayn = oxirgi heartbeat `ONLINE_WINDOW` ichida. Oflaynga o'tish hodisa emas: panel `last_seen`
  va `online_window_seconds` bo'yicha o'zi hisoblaydi (heartbeat kelmay qoladi).
- `presence.changed` faqat holat o'zgarganda (qaytib kelish yoki boshqa faoliyat) o'qituvchi
  panelining `monitor-<section_id>` kanaliga ketadi — har heartbeat'da emas (MON-06: ≤ 5 s).
- Faqat faoliyat turi, mavzu kodi, qadam va niqoblangan sahifa yo'li saqlanadi; AI'ga yuborilmaydi.
"""

from __future__ import annotations

import functools
from collections.abc import Iterable
from datetime import datetime, timedelta
from typing import Any

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from apps.accounts.models import User
from apps.monitoring import active_time
from apps.monitoring.models import PresenceKind, StudentPresence
from apps.monitoring.realtime import monitor_group
from apps.sections.access import visible_sections
from apps.sections.models import Membership, Section
from apps.sections.realtime import _safe_send
from config.api import api_datetime

ONLINE_WINDOW = timedelta(seconds=60)
# "Jonli (N)" ro'yxati chegarasi (soni — to'liq); admin barcha guruhlarni ko'radi.
LIVE_LIST_MAX = 200


def is_online(last_seen: datetime | None, now: datetime) -> bool:
    return last_seen is not None and now - last_seen <= ONLINE_WINDOW


def touch(
    student_id: int,
    *,
    kind: str,
    topic_id: int | None,
    step: str | None = None,
    path: str | None = None,
    active_section: int | None = None,
    now: datetime | None = None,
) -> tuple[StudentPresence, bool]:
    """Heartbeat: (qator, o'zgardimi). `step`/`path` None — shu faoliyatda joriy qiymat saqlanadi.

    Ichki chaqiruvchi (masalan, keyinchalik qadamsiz heartbeat) qadamni o'chirib yubormasligi uchun.
    `active_section` — talaba faol bo'lsa uning guruhi: oldingi heartbeat'dan beri o'tgan vaqt
    faol vaqtga qo'shiladi (MON-11, `active_time`).
    """
    at = now or timezone.now()
    with transaction.atomic():
        _, created = StudentPresence.objects.get_or_create(
            student_id=student_id,
            defaults={"kind": kind, "topic_id": topic_id, "last_seen": at},
        )
        row = StudentPresence.objects.select_for_update().get(student_id=student_id)
        same_place = (row.kind, row.topic_id) == (kind, topic_id)
        new_step = step if step is not None else (row.step if same_place else "")
        new_path = path if path is not None else (row.path if same_place else "")
        before = (row.kind, row.topic_id, row.step, row.path)
        returned = created or not is_online(row.last_seen, at)
        if active_section is not None and not created:
            active_time.add(
                student_id,
                active_section,
                kind=row.kind,
                topic_id=row.topic_id,
                since=row.last_seen,
                now=at,
            )
        row.kind, row.topic_id, row.step, row.path = kind, topic_id, new_step, new_path
        row.last_seen = max(row.last_seen, at)
        row.save()
    changed = returned or before != (kind, topic_id, new_step, new_path)
    return row, changed


def _activity(row: StudentPresence | None, now: datetime) -> dict[str, Any] | None:
    if row is None or not is_online(row.last_seen, now):
        return None
    return {
        "kind": row.kind,
        "topic": row.topic.code if row.topic else None,
        "step": row.step,
        "path": row.path,
    }


def _student(user: User) -> dict[str, Any]:
    return {"id": user.pk, "hemis_id": user.hemis_id, "full_name": user.full_name}


def entry(student: User, row: StudentPresence | None, now: datetime) -> dict[str, Any]:
    return {
        "student": _student(student),
        "online": row is not None and is_online(row.last_seen, now),
        "last_seen": api_datetime(row.last_seen) if row is not None else None,
        "activity": _activity(row, now),
    }


def _row_of(student: User) -> StudentPresence | None:
    try:
        return student.presence
    except StudentPresence.DoesNotExist:
        return None


def section_presence(section_id: int, now: datetime | None = None) -> list[dict[str, Any]]:
    """Guruhning barcha tasdiqlangan talabalari (FIO bo'yicha) — bitta so'rov."""
    at = now or timezone.now()
    members: QuerySet[Membership] = (
        Membership.objects.approved()
        .filter(section_id=section_id)
        .select_related("student__presence__topic")
        .order_by("student__full_name", "student_id")
    )
    return [entry(m.student, _row_of(m.student), at) for m in members]


def live(user: User, now: datetime | None = None) -> dict[str, Any]:
    """O'qituvchining (admin — barcha) guruhlaridagi onlayn talabalar: soni va ro'yxati."""
    at = now or timezone.now()
    online = Membership.objects.approved().filter(
        section__in=visible_sections(user),
        student__presence__last_seen__gte=at - ONLINE_WINDOW,
    )
    rows = list(
        online.select_related("student__presence__topic", "section").order_by(
            "section__name", "student__full_name", "student_id"
        )[: LIVE_LIST_MAX + 1]
    )
    count = len(rows) if len(rows) <= LIVE_LIST_MAX else online.count()
    return {
        "count": count,
        "students": [_live_entry(m, at) for m in rows[:LIVE_LIST_MAX]],
    }


def _live_entry(membership: Membership, now: datetime) -> dict[str, Any]:
    section: Section = membership.section
    return {
        **entry(membership.student, _row_of(membership.student), now),
        "section": {"id": section.pk, "name": section.name},
    }


def publish(section_ids: Iterable[int], student: User, row: StudentPresence) -> None:
    """Tranzaksiya tasdiqlangach o'qituvchi paneliga (Redis yo'q bo'lsa — jim, panel polling)."""
    message = {"type": "presence.changed", "presence": entry(student, row, timezone.now())}
    for section_id in section_ids:
        transaction.on_commit(functools.partial(_safe_send, monitor_group(section_id), message))


def record(
    student: User,
    section_id: int,
    *,
    kind: str = PresenceKind.OTHER,
    topic_id: int | None = None,
    step: str | None = None,
    path: str | None = None,
    active: bool = False,
) -> StudentPresence:
    row, changed = touch(
        student.pk,
        kind=kind,
        topic_id=topic_id,
        step=step,
        path=path,
        active_section=section_id if active else None,
    )
    if changed:
        publish([section_id], student, row)
    return row
