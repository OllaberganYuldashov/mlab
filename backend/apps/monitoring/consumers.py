"""O'qituvchining jonli monitoring ulanishi (MON-06): `ws/sections/<id>/monitoring`.

Faqat o'z guruhining o'qituvchisi yoki admin (`visible_sections` — HTTP bilan bir qoida); begona
o'qituvchi va talaba — 4403. Mijoz yozgani o'qilmaydi. Umr chegarasi, ulanishlar soni va
`force.close` — talaba ulanishi bilan bir xil (`StudentConsumer`).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from typing import Any

from channels.db import database_sync_to_async

from apps.accounts.models import Role, User
from apps.monitoring.realtime import monitor_group
from apps.sections.access import visible_sections
from apps.sections.consumers import (
    CLOSE_ERROR,
    CLOSE_FORBIDDEN,
    CLOSE_RECONNECT,
    CLOSE_TOO_MANY,
    MAX_LIFETIME_SECONDS,
    StudentConsumer,
)
from apps.sections.realtime import user_group

logger = logging.getLogger("mlab.realtime")
STAFF_ROLES = (Role.INSTRUCTOR, Role.ADMIN, Role.SUPER_ADMIN)


def _can_monitor_sync(user: Any, section_id: int) -> bool:
    if not isinstance(user, User) or not user.is_authenticated or not user.is_active:
        return False
    if user.role not in STAFF_ROLES or user.must_change_password:
        return False
    return visible_sections(user).filter(pk=section_id).exists()


class MonitorConsumer(StudentConsumer):
    def target_group(self, section_id: int) -> str:
        """Ulanish qo'shiladigan guruh (chat xodim ulanishi uni almashtiradi — COM-01)."""
        return monitor_group(section_id)

    async def connect(self) -> None:
        self.groups_joined = []
        user = self.scope.get("user")
        accepted = False
        try:
            section_id = int(self.scope["url_route"]["kwargs"]["section_id"])
            if not await database_sync_to_async(_can_monitor_sync)(user, section_id):
                await self.close(code=CLOSE_FORBIDDEN)
                return
            if not await self._claim_slot(user.pk):
                await self.close(code=CLOSE_TOO_MANY)
                return
            for group in (self.target_group(section_id), user_group(user.pk)):
                await self.channel_layer.group_add(group, self.channel_name)
                self.groups_joined.append(group)
            # group_add dan oldin ruxsat olingan bo'lsa, force.close yetib bormagan bo'lishi mumkin.
            if not await database_sync_to_async(_can_monitor_sync)(user, section_id):
                await self.close(code=CLOSE_FORBIDDEN)
                return
            await self.accept()
            accepted = True
        except Exception:  # DB yoki Redis ishlamayapti - toza yopish
            logger.exception("monitor.connect_failed", extra={"event": "monitor.connect_failed"})
            with contextlib.suppress(Exception):
                await self.close(code=CLOSE_ERROR)
            return
        finally:
            if not accepted:
                await self._cleanup()
        loop = asyncio.get_running_loop()
        self.expiry = loop.call_later(
            MAX_LIFETIME_SECONDS, lambda: asyncio.ensure_future(self.close(code=CLOSE_RECONNECT))
        )

    async def monitor_tile(self, event: dict[str, Any]) -> None:
        await self.send_json(event)

    async def presence_changed(self, event: dict[str, Any]) -> None:
        """MON-09 (#569): talaba onlayn bo'ldi yoki faoliyati o'zgardi."""
        await self.send_json(event)
