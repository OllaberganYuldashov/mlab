"""Chat xabarlarini real vaqtda yetkazish (COM-01).

Talabalar — mavjud `ws/student` ulanishi orqali (`section-<id>` guruhi); o'qituvchi va admin —
`ws/sections/<id>/chat` (`chat-staff-<id>` guruhi). Xabar commit'dan keyin; Redis yo'q bo'lsa amal
buzilmaydi (panel davriy so'rov bilan oladi).
"""

from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.sections.realtime import _safe_send, section_group


def staff_group(section_id: int) -> str:
    return f"chat-staff-{section_id}"


def publish(section_id: int, message: dict[str, Any]) -> None:
    event = {"type": "chat.message", "message": message}

    def send() -> None:
        _safe_send(section_group(section_id), event)
        _safe_send(staff_group(section_id), event)

    transaction.on_commit(send)
