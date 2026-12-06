"""MON-01, COM-01 (#439): WebSocket ulanish xatosida tozalash va MonitorConsumer recheck."""

from __future__ import annotations

from typing import Any

import pytest
from asgiref.sync import async_to_sync
from asgiref.testing import ApplicationCommunicator
from django.core.cache import cache

from apps.monitoring import consumers as mon_consumers
from apps.sections import consumers as sec_consumers
from config.asgi import application
from tests.labs.test_lab_05_autosave import _approved

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def _clean_cache() -> Any:
    cache.clear()
    yield
    cache.clear()


async def _connect_ws(user: Any, path: str) -> dict[str, Any]:
    ws = ApplicationCommunicator(  # type: ignore[no-untyped-call]
        application,
        {
            "type": "websocket",
            "path": path,
            "headers": [(b"host", b"localhost"), (b"origin", b"http://localhost")],
            "subprotocols": [],
            "user": user,
        },
    )
    await ws.send_input({"type": "websocket.connect"})  # type: ignore[no-untyped-call]
    reply: dict[str, Any] = await ws.receive_output(timeout=3)  # type: ignore[no-untyped-call]
    await ws.wait(timeout=1)  # type: ignore[no-untyped-call]
    return reply


def test_mon_01_student_connect_error_releases_slot_and_discards_joined_group(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = _approved()
    from channels.layers import get_channel_layer

    layer = get_channel_layer()
    assert layer is not None
    orig_add = layer.group_add
    orig_discard = layer.group_discard
    added: list[str] = []
    discarded: list[str] = []

    async def flaky_add(group: str, channel: str) -> None:
        if len(added) == 1:
            raise RuntimeError("redis failed on second group")
        added.append(group)
        await orig_add(group, channel)

    async def spy_discard(group: str, channel: str) -> None:
        discarded.append(group)
        await orig_discard(group, channel)

    monkeypatch.setattr(layer, "group_add", flaky_add)
    monkeypatch.setattr(layer, "group_discard", spy_discard)

    reply = async_to_sync(_connect_ws)(lab.student, "/ws/student")
    assert (reply["type"], reply["code"]) == ("websocket.close", 1011)
    assert cache.get(f"ws:conn:{lab.student_id}") is None
    assert discarded == added
    assert len(discarded) == 1


def test_mon_01_monitor_connect_error_releases_slot_and_discards_joined_group(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = _approved()
    instructor = lab.section.instructor
    from channels.layers import get_channel_layer

    layer = get_channel_layer()
    assert layer is not None
    orig_add = layer.group_add
    orig_discard = layer.group_discard
    added: list[str] = []
    discarded: list[str] = []

    async def flaky_add(group: str, channel: str) -> None:
        if len(added) == 1:
            raise RuntimeError("redis failed")
        added.append(group)
        await orig_add(group, channel)

    async def spy_discard(group: str, channel: str) -> None:
        discarded.append(group)
        await orig_discard(group, channel)

    monkeypatch.setattr(layer, "group_add", flaky_add)
    monkeypatch.setattr(layer, "group_discard", spy_discard)

    reply = async_to_sync(_connect_ws)(instructor, f"/ws/sections/{lab.section_id}/monitoring")
    assert (reply["type"], reply["code"]) == ("websocket.close", 1011)
    assert cache.get(f"ws:conn:{instructor.pk}") is None
    assert discarded == added
    assert len(discarded) == 1


def test_mon_01_monitor_auth_revoked_during_connect_cleans_up_slot_and_groups(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = _approved()
    instructor = lab.section.instructor
    from channels.layers import get_channel_layer

    layer = get_channel_layer()
    assert layer is not None
    discarded: list[str] = []
    orig_discard = layer.group_discard

    async def spy_discard(group: str, channel: str) -> None:
        discarded.append(group)
        await orig_discard(group, channel)

    monkeypatch.setattr(layer, "group_discard", spy_discard)

    calls: list[bool] = []
    orig_check = mon_consumers._can_monitor_sync

    def flaky_check(user: Any, section_id: int) -> bool:
        allowed = orig_check(user, section_id) if not calls else False
        calls.append(allowed)
        return allowed

    monkeypatch.setattr(mon_consumers, "_can_monitor_sync", flaky_check)

    reply = async_to_sync(_connect_ws)(instructor, f"/ws/sections/{lab.section_id}/monitoring")
    assert calls == [True, False]
    assert (reply["type"], reply["code"]) == ("websocket.close", 4403)
    assert cache.get(f"ws:conn:{instructor.pk}") is None
    assert len(discarded) == 2


def test_mon_01_slot_ttl_refreshed_and_counter_never_negative(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = _approved()
    key = f"ws:conn:{lab.student_id}"
    raw_key = cache.make_and_validate_key(key)
    redis_client = cache._cache.get_client(raw_key, write=True)  # type: ignore[attr-defined]

    async def scenario() -> None:
        c1 = sec_consumers.StudentConsumer()
        c2 = sec_consumers.StudentConsumer()
        assert await c1._claim_slot(lab.student_id) is True
        redis_client.expire(raw_key, 10)
        assert await c2._claim_slot(lab.student_id) is True
        assert int(redis_client.get(raw_key)) == 2
        assert redis_client.ttl(raw_key) > 100

        await c1._release()
        await c2._release()
        assert redis_client.get(raw_key) is None

        # Ortiqcha release ham manfiyga tushirmaydi
        c3 = sec_consumers.StudentConsumer()
        c3.slot_key = key
        await c3._release()
        assert redis_client.get(raw_key) is None

    async_to_sync(scenario)()

    # Non-Redis fallback ham manfiyga tushirmaydi
    from django.core.cache.backends.locmem import LocMemCache

    mem = LocMemCache("ws-test", {})
    monkeypatch.setattr(sec_consumers, "cache", mem)

    async def mem_scenario() -> None:
        c = sec_consumers.StudentConsumer()
        assert await c._claim_slot(999) is True
        await c._release()
        assert await mem.aget("ws:conn:999") is None
        c.slot_key = "ws:conn:999"
        await c._release()
        assert await mem.aget("ws:conn:999") is None

    async_to_sync(mem_scenario)()
