"""O'qituvchi paneliga jonli yangilanish (MON-06): `monitor-<section_id>` kanali.

Xabar tranzaksiya tasdiqlangandan keyin ketadi; Redis ishlamasa talaba amali buzilmaydi
(`sections.realtime._safe_send`), panel esa REST snapshot bilan polling'ga o'tadi.
"""

from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.sections.realtime import _safe_send


def monitor_group(section_id: int) -> str:
    return f"monitor-{section_id}"


def publish_tile(section_id: int, topic_code: str, tile: dict[str, Any]) -> None:
    message = {"type": "monitor.tile", "topic": topic_code, "tile": tile}
    transaction.on_commit(lambda: _safe_send(monitor_group(section_id), message))
