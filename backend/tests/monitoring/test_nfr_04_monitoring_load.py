"""NFR-04, MON-06 (#233, I4 yakuni): yuklama — 60 talaba x 5 s heartbeat bitta jarayonda.

Haqiqiy PostgreSQL va Redis kanal qatlami bilan: 60 talaba ketma-ket faollik yuboradi, o'qituvchi
WebSocket'i har plitkani oladi. Bitta "aylana" (60 heartbeat + yetkazish) 5 soniyalik oynaga
sig'ishi kerak — demak bitta web jarayoni 60 talabalik guruhni NFR-04 (≤ 5 s) bilan ko'taradi.
O'lchov natijalari `docs/iterations/I4.md` ga yoziladi.
"""

from __future__ import annotations

import statistics
import time
from typing import Any

import pytest
from asgiref.sync import async_to_sync, sync_to_async
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.sections.models import Membership
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.monitoring.test_mon_06_channel import _classmate, _url, _Ws

pytestmark = pytest.mark.django_db(transaction=True)

STUDENTS = 60
WINDOW = 5.0  # s: NFR-04 / MON-06


@pytest.fixture(autouse=True)
def _clean_cache() -> Any:
    cache.clear()
    yield
    cache.clear()


def _group(size: int) -> list[Membership]:
    first = _approved()
    return [first, *(_classmate(first) for _ in range(size - 1))]


def test_nfr_04_sixty_students_heartbeat_round_fits_5_seconds() -> None:
    members = _group(STUDENTS)
    section = members[0].section
    clients = [_client(m.student) for m in members]

    async def scenario() -> tuple[list[float], float, set[int]]:
        ws = _Ws(section.instructor, section.pk)
        assert (await ws.connect())["type"] == "websocket.accept"
        latencies: list[float] = []
        seen: set[int] = set()
        round_started = time.monotonic()
        for i, client in enumerate(clients):
            started = time.monotonic()
            response = await sync_to_async(client.post)(
                "/api/labs/M01/activity", {"error": f"ValueError: {i}"}, format="json"
            )
            assert response.status_code == 204
            message = await ws.receive(timeout=WINDOW)
            latencies.append(time.monotonic() - started)
            assert message["type"] == "monitor.tile"
            seen.add(message["tile"]["student"]["id"])
        total = time.monotonic() - round_started
        await ws.disconnect()
        return latencies, total, seen

    latencies, total, seen = async_to_sync(scenario)()
    p95 = statistics.quantiles(latencies, n=20)[-1]
    # O'lchov natijasi `-s` bilan ko'rinadi (I4.md).
    print(
        f"NFR-04: {STUDENTS} heartbeat, aylana {total:.2f} s, "
        f"median {statistics.median(latencies) * 1000:.0f} ms, p95 {p95 * 1000:.0f} ms, "
        f"max {max(latencies) * 1000:.0f} ms"
    )
    assert seen == {m.student_id for m in members}
    assert total < WINDOW
    assert max(latencies) < WINDOW


def test_nfr_04_heartbeat_and_snapshot_queries_do_not_grow_with_group() -> None:
    """Har heartbeat va o'qituvchi snapshot'i so'rovlari guruh hajmiga bog'liq emas (N+1 yo'q)."""

    def measure(size: int) -> tuple[int, int]:
        members = _group(size)
        for m in members:
            assert (
                _client(m.student).post("/api/labs/M01/activity", {}, format="json").status_code
                == 204
            )
        with CaptureQueriesContext(connection) as beat:
            response = _client(members[-1].student).post(
                "/api/labs/M01/activity", {"error": "NameError: x"}, format="json"
            )
        assert response.status_code == 204
        teacher = _client(members[0].section.instructor)
        with CaptureQueriesContext(connection) as snap:
            response = teacher.get(_url(members[0]))
        assert response.status_code == 200
        assert len(response.json()["tiles"]) == size
        cache.clear()  # throttle hisoblagichlari keyingi o'lchovga ta'sir qilmasin
        return len(beat), len(snap)

    small = measure(3)
    large = measure(STUDENTS)
    assert large == small
