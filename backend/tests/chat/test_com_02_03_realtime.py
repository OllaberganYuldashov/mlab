"""COM-02, COM-03 (I4-10/11): chat holati va e'lon o'zgarishi real vaqtda guruh talabasiga va
xodimga yetadi; begona guruh olmaydi. Xabarni o'chirish — `chat.message` (deleted)."""

from __future__ import annotations

from typing import Any

import pytest
from asgiref.sync import async_to_sync, sync_to_async
from rest_framework.test import APIClient

from apps.chat.models import ChatMessage
from tests.chat.test_com_01_realtime import StaffWs
from tests.sections.test_acc_05_realtime import WsClient, _approved

pytestmark = pytest.mark.django_db(transaction=True)


def _events(action: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool]:
    mine = _approved()
    other = _approved()
    section = mine.section

    async def scenario() -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool]:
        student_ws, staff_ws, other_ws = (
            WsClient(mine.student),
            StaffWs(section.instructor, section.pk),
            WsClient(other.student),
        )
        for ws in (student_ws, staff_ws, other_ws):
            assert await ws.connect()
        count = await sync_to_async(action)(mine)
        to_student = [await student_ws.receive_json_from() for _ in range(count)]
        to_staff = [await staff_ws.receive_json_from() for _ in range(count)]
        nothing = await other_ws.receive_nothing(timeout=0.5)
        for ws in (student_ws, staff_ws, other_ws):
            await ws.disconnect()
        return to_student, to_staff, nothing

    return async_to_sync(scenario)()


def _instructor(membership: Any) -> APIClient:
    client = APIClient()
    client.force_authenticate(membership.section.instructor)
    return client


def test_com_02_close_open_and_delete_reach_section() -> None:
    def act(membership: Any) -> int:
        section = membership.section
        client = _instructor(membership)
        url = f"/api/sections/{section.pk}/settings"
        assert client.patch(url, {"chat_enabled": False}, format="json").status_code == 200
        message = ChatMessage.objects.create(section=section, author=membership.student, text="x")
        deleted = client.delete(f"/api/sections/{section.pk}/chat/{message.pk}")
        assert deleted.status_code == 204
        return 2

    to_student, to_staff, nothing = _events(act)
    assert to_student[0] == {"type": "chat.state", "chat_enabled": False}
    assert to_student[1]["type"] == "chat.message"
    assert to_student[1]["message"]["deleted"] is True
    assert to_student[1]["message"]["text"] == ""
    assert to_staff == to_student
    assert nothing is True


def test_com_03_announcement_change_reaches_section() -> None:
    def act(membership: Any) -> int:
        url = f"/api/sections/{membership.section.pk}/announcements"
        assert (
            _instructor(membership).post(url, {"text": "E'lon"}, format="json").status_code == 201
        )
        return 1

    to_student, to_staff, nothing = _events(act)
    assert to_student == to_staff == [{"type": "announcements.changed"}]
    assert nothing is True
