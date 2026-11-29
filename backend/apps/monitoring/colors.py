"""Plitka rangi (MON-01) — sof funksiya, vaqt tashqaridan beriladi (testlar soatsiz).

SRS: kulrang — faol emas, ko'k — ishlayapti, sariq — 5 daqiqadan ortiq bir joyda yoki takroriy
xato, qizil — yordam so'radi yoki 10 daqiqadan ortiq qiynalmoqda, yashil — topshirdi.
"Qiynalmoqda" — bir qadamda 10 daqiqadan ortiq (sariq holat davom etmoqda).
Ustuvorlik: yashil > yordam (qizil) > faol emas > qizil > sariq > ko'k.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from enum import StrEnum

from apps.monitoring.models import LiveStatus

# Heartbeat ~15 s; 2 daqiqa javob bo'lmasa — tab yopilgan yoki tarmoq yo'q.
ACTIVE_WINDOW = timedelta(minutes=2)
STUCK_YELLOW = timedelta(minutes=5)
STUCK_RED = timedelta(minutes=10)
REPEATED_ERRORS = 3


class TileColor(StrEnum):
    GRAY = "gray"
    BLUE = "blue"
    YELLOW = "yellow"
    RED = "red"
    GREEN = "green"


def tile_color(status: LiveStatus | None, *, submitted: bool, now: datetime) -> TileColor:
    if submitted:
        return TileColor.GREEN
    if status is None:
        return TileColor.GRAY
    if status.help_requested_at is not None:
        return TileColor.RED
    if status.last_seen is None or now - status.last_seen > ACTIVE_WINDOW:
        return TileColor.GRAY
    on_step = now - status.step_since if status.step_since is not None else timedelta(0)
    if on_step > STUCK_RED:
        return TileColor.RED
    if on_step > STUCK_YELLOW or status.errors_on_step >= REPEATED_ERRORS:
        return TileColor.YELLOW
    return TileColor.BLUE
