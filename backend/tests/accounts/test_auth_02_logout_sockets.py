"""AUTH-02, MON-01, COM-01 (#553, S-09): chiqishda ochiq WebSocket'lar darhol yopiladi.

Oldin `LogoutView` faqat sessiyani tugatardi — monitoring va chat soketi umumiy kompyuterda
`MAX_LIFETIME_SECONDS` (15 daqiqa) gacha hodisa olishda davom etardi.
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from asgiref.sync import async_to_sync, sync_to_async
from asgiref.testing import ApplicationCommunicator
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.sections.consumers import CLOSE_RECONNECT
from config.asgi import application
from tests.labs.test_lab_05_autosave import _approved

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def _clean_cache() -> Any:
    cache.clear()  # ulanish slotlari (CLOSE_TOO_MANY) oldingi testlardan qolmasin
    yield
    cache.clear()


def _ws(user: Any, path: str) -> ApplicationCommunicator:
    return ApplicationCommunicator(  # type: ignore[no-untyped-call]
        application,
        {
            "type": "websocket",
            "path": path,
            "headers": [(b"host", b"localhost"), (b"origin", b"http://localhost")],
            "subprotocols": [],
            "user": user,
        },
    )


def _logged_in(user: Any) -> APIClient:
    client = APIClient()
    client.force_login(user)
    return client


async def _open(comm: ApplicationCommunicator) -> None:
    await comm.send_input({"type": "websocket.connect"})  # type: ignore[no-untyped-call]
    reply = await comm.receive_output(timeout=3)  # type: ignore[no-untyped-call]
    assert reply["type"] == "websocket.accept"


async def _wait_close(comm: ApplicationCommunicator) -> dict[str, Any]:
    while True:  # oldin kelgan holat xabarlari o'tkazib yuboriladi
        reply: dict[str, Any] = await comm.receive_output(timeout=5)  # type: ignore[no-untyped-call]
        if reply["type"] == "websocket.close":
            return reply


def test_auth_02_logout_closes_instructor_monitor_and_chat_sockets() -> None:
    membership = _approved()
    section_id = membership.section_id
    instructor = membership.section.instructor
    client = _logged_in(instructor)

    async def scenario() -> list[int]:
        monitor = _ws(instructor, f"/ws/sections/{section_id}/monitoring")
        chat = _ws(instructor, f"/ws/sections/{section_id}/chat")
        await _open(monitor)
        await _open(chat)
        response = await sync_to_async(client.post)("/api/auth/logout")
        assert response.status_code == 204
        return [(await _wait_close(c))["code"] for c in (monitor, chat)]

    assert async_to_sync(scenario)() == [CLOSE_RECONNECT, CLOSE_RECONNECT]
    assert client.get("/api/auth/me").status_code in (401, 403)


def test_auth_02_logout_closes_student_socket_only_own() -> None:
    first, other = _approved(), _approved()
    client = _logged_in(first.student)

    async def scenario() -> tuple[int, bool]:
        own = _ws(first.student, "/ws/student")
        foreign = _ws(other.student, "/ws/student")
        await _open(own)
        await _open(foreign)
        await sync_to_async(client.post)("/api/auth/logout")
        code = (await _wait_close(own))["code"]
        # Boshqa foydalanuvchining soketi yopilmaydi (chiqishda hech narsa yo'q).
        await asyncio.sleep(0.5)
        foreign_closed = not foreign.output_queue.empty()
        await foreign.send_input({"type": "websocket.disconnect", "code": 1000})  # type: ignore[no-untyped-call]
        await foreign.wait(timeout=3)  # type: ignore[no-untyped-call]
        return code, foreign_closed

    code, foreign_closed = async_to_sync(scenario)()
    assert code == CLOSE_RECONNECT
    assert foreign_closed is False


def test_auth_02_anonymous_logout_rejected() -> None:
    assert APIClient().post("/api/auth/logout").status_code in (401, 403)
