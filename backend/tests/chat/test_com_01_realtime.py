"""COM-01 (I4-09): chat xabari real vaqtda — guruh talabalariga (`ws/student`) va xodimga
(`ws/sections/<id>/chat`); begona guruh va begona o'qituvchi olmaydi."""

from __future__ import annotations

from typing import Any

import pytest
from asgiref.sync import async_to_sync, sync_to_async
from asgiref.testing import ApplicationCommunicator
from rest_framework.test import APIClient

from config.asgi import application
from tests.sections.factories import make_instructor
from tests.sections.test_acc_05_realtime import WsClient, _approved

pytestmark = pytest.mark.django_db(transaction=True)


class StaffWs(WsClient):
    def __init__(self, user: Any, section_id: int) -> None:
        super().__init__(user)
        scope = dict(self.comm.scope)
        scope["path"] = f"/ws/sections/{section_id}/chat"
        self.comm = ApplicationCommunicator(application, scope)  # type: ignore[no-untyped-call]


def test_com_01_only_own_staff_connects() -> None:
    membership = _approved()
    section_id = membership.section_id
    users = (membership.section.instructor, make_instructor(), membership.student)

    async def scenario() -> list[bool]:
        results = []
        for user in users:
            ws = StaffWs(user, section_id)
            ok = await ws.connect()
            if ok:
                await ws.disconnect()
            results.append(ok)
        return results

    own, stranger, student = async_to_sync(scenario)()
    assert (own, stranger, student) == (True, False, False)


def test_com_01_message_reaches_section_only() -> None:
    mine = _approved()
    other = _approved()
    section = mine.section

    async def scenario() -> tuple[dict[str, Any], dict[str, Any], bool]:
        student_ws, staff_ws, other_ws = (
            WsClient(mine.student),
            StaffWs(section.instructor, section.pk),
            WsClient(other.student),
        )
        assert await student_ws.connect()
        assert await staff_ws.connect()
        assert await other_ws.connect()

        def post() -> None:
            client = APIClient()
            client.force_authenticate(mine.student)
            assert client.post("/api/me/chat", {"text": "Salom"}, format="json").status_code == 201

        await sync_to_async(post)()
        to_student = await student_ws.receive_json_from()
        to_staff = await staff_ws.receive_json_from()
        nothing = await other_ws.receive_nothing(timeout=0.5)
        for ws in (student_ws, staff_ws, other_ws):
            await ws.disconnect()
        return to_student, to_staff, nothing

    to_student, to_staff, nothing = async_to_sync(scenario)()
    assert to_student["type"] == "chat.message"
    assert to_student["message"]["text"] == "Salom"
    assert to_staff == to_student
    assert nothing is True
