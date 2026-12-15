"""Chat xabarlari, chat holati va e'lonlarni real vaqtda yetkazish (COM-01..03).

Talabalar — mavjud `ws/student` ulanishi orqali (`section-<id>` guruhi); o'qituvchi va admin —
`ws/sections/<id>/chat` (`chat-staff-<id>` guruhi). Xabar commit'dan keyin; Redis yo'q bo'lsa amal
buzilmaydi (panel davriy so'rov bilan oladi).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.db import transaction

from apps.sections.realtime import _safe_send, section_group, user_group


def staff_group(section_id: int) -> str:
    return f"chat-staff-{section_id}"


def _broadcast(section_id: int, event: dict[str, Any]) -> None:
    def send() -> None:
        _safe_send(section_group(section_id), event)
        _safe_send(staff_group(section_id), event)

    transaction.on_commit(send)


def publish(section_id: int, message: dict[str, Any]) -> None:
    """Yangi yoki o'zgargan (o'chirilgan) xabar — mijoz ID bo'yicha almashtiradi.

    COM-08: `thread` — suhbat kaliti (`section` yoki `lab:<mavzu>`), mijoz o'qilmaganlarni oshiradi.
    """
    thread = "section" if message.get("scope") != "lab" else f"lab:{message.get('topic')}"
    _broadcast(section_id, {"type": "chat.message", "thread": thread, "message": message})


def publish_direct(section_id: int, user_ids: Iterable[int], message: dict[str, Any]) -> None:
    """Shaxsiy xabar (faqat yuboruvchi va qabul qiluvchilarning `user-<id>` kanaliga).

    COM-08: har ishtirokchiga o'z kaliti (`direct:<boshqalar>`) va `muted` — mute bildirishnomani
    o'chiradi, xabarni emas (xabar baribir yuboriladi).
    """
    from apps.chat.threads import direct_key, muted_direct  # threads -> models; aylanma importsiz

    targets = sorted(set(user_ids))
    if not targets:
        return
    muted = muted_direct(section_id, targets)
    events = []
    for uid in targets:
        key = direct_key(targets, uid)
        events.append(
            (
                uid,
                {
                    "type": "chat.message",
                    "thread": key,
                    "muted": (uid, key) in muted,
                    "message": message,
                },
            )
        )

    def send() -> None:
        for uid, event in events:
            _safe_send(user_group(uid), event)

    transaction.on_commit(send)


def publish_read(user_id: int, thread: str, last_read_id: int) -> None:
    """COM-08: o'qildi belgisi foydalanuvchining boshqa tab/qurilmalariga."""
    event = {"type": "chat.read", "thread": thread, "last_read_id": last_read_id}
    transaction.on_commit(lambda: _safe_send(user_group(user_id), event))


def publish_hidden(user_id: int, message_id: int) -> None:
    """COM-08: "faqat menda o'chirish" — foydalanuvchining boshqa tab/qurilmalaridan ham olinadi."""
    event = {"type": "chat.hidden", "message_id": message_id}
    transaction.on_commit(lambda: _safe_send(user_group(user_id), event))


def publish_lab_state(section_id: int, topic_code: str, is_open: bool) -> None:
    """COM-02/COM-04: laboratoriya izohlari kanali yopildi yoki ochildi."""
    _broadcast(
        section_id,
        {"type": "chat.lab_state", "topic": topic_code, "is_open": is_open},
    )


def publish_state(section_id: int, enabled: bool) -> None:
    """COM-02: chat yopildi yoki ochildi (samarali qiymat)."""
    _broadcast(section_id, {"type": "chat.state", "chat_enabled": enabled})


def announcements_changed(section_id: int) -> None:
    """COM-03: e'lonlar o'zgardi — mijoz ro'yxatni qayta oladi (matn kanalga yozilmaydi)."""
    _broadcast(section_id, {"type": "announcements.changed"})
