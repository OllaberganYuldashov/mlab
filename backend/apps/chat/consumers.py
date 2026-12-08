"""O'qituvchi va adminning chat ulanishi (COM-01): `ws/sections/<id>/chat`.

Talabalar chat xabarlarini mavjud `ws/student` ulanishi orqali oladi (`section-<id>` guruhi). Bu
ulanish — faqat shu guruhni ko'ra oladigan xodim (`visible_sections`); boshqalar — 4403.
Mijoz yozgani o'qilmaydi (xabar REST orqali yuboriladi).
Umr va ulanishlar chegarasi — `MonitorConsumer` dan.
"""

from __future__ import annotations

from apps.chat.realtime import staff_group
from apps.monitoring.consumers import MonitorConsumer


class StaffChatConsumer(MonitorConsumer):
    def target_group(self, section_id: int) -> str:
        return staff_group(section_id)
