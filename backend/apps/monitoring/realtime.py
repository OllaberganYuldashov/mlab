"""O'qituvchi paneliga jonli yangilanish (MON-06): `monitor-<section_id>` kanali.

Xabar tranzaksiya tasdiqlangandan keyin ketadi; Redis ishlamasa talaba amali buzilmaydi
(`sections.realtime._safe_send`), panel esa REST snapshot bilan polling'ga o'tadi.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from django.db import transaction
from django.utils import timezone

from apps.monitoring import snapshot
from apps.sections.realtime import _safe_send

if TYPE_CHECKING:
    from apps.courses.models import Topic
    from apps.sections.models import Section


def monitor_group(section_id: int) -> str:
    return f"monitor-{section_id}"


def publish_tile(section_id: int, topic_code: str, tile: dict[str, Any]) -> None:
    message = {"type": "monitor.tile", "topic": topic_code, "tile": tile}
    transaction.on_commit(lambda: _safe_send(monitor_group(section_id), message))


def publish_student(section: Section, topic: Topic, student_id: int) -> dict[str, Any] | None:
    """Shu talabaning yangi plitkasi o'qituvchi paneliga (Redis yo'q bo'lsa — jim)."""
    result = None
    for tile in snapshot.tiles(section, topic, timezone.now(), student_ids=[student_id]):
        publish_tile(section.pk, topic.code, tile)
        result = tile
    return result
