"""Talabaning WebSocket ulanishi (ACC-05). Faqat serverdan xabar; mijoz yozgani o'qilmaydi.

Ulanish shartlari HTTP bilan bir xil: tizimga kirgan, faol, `student`, parol almashtirish talab
qilinmagan (`must_change_password`) va tasdiqlangan a'zo. Faqat o'z guruhi kanaliga yoziladi.

Ruxsat ulanishda tekshiriladi, shuning uchun (security-reviewer):
- ulanish ko'pi bilan `MAX_LIFETIME` yashaydi — mijoz qayta ulanadi va tekshiruv qayta o'tadi
  (nofaol qilish, parol tiklash, sessiya tugashi shu muddatda kuchga kiradi);
- a'zolik o'zgarsa (chiqarish, o'tkazish) talabaning `user-<id>` kanaliga `force.close` keladi.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from typing import Any

from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.core.cache import cache

from apps.accounts.models import Role, User
from apps.sections.models import Membership
from apps.sections.realtime import section_group, user_group

logger = logging.getLogger("mlab.realtime")
MAX_LIFETIME_SECONDS = 15 * 60
CLOSE_FORBIDDEN = 4403
CLOSE_ERROR = 1011
CLOSE_RECONNECT = 4000
CLOSE_TOO_MANY = 4429
# #95: bir foydalanuvchiga bir vaqtda ochiq ulanishlar (bir nechta tab va qayta ulanish uchun).
MAX_CONNECTIONS_PER_USER = 5
SLOT_TTL_SECONDS = MAX_LIFETIME_SECONDS + 60

_CLAIM_SLOT_LUA = """
local v = tonumber(redis.call("GET", KEYS[1]) or "0")
if not v or v < 0 then v = 0 end
if v >= tonumber(ARGV[1]) then
    redis.call("EXPIRE", KEYS[1], tonumber(ARGV[2]))
    return 0
end
local nv = v + 1
redis.call("SET", KEYS[1], nv, "EX", tonumber(ARGV[2]))
return nv
"""

_RELEASE_SLOT_LUA = """
local raw = redis.call("GET", KEYS[1])
if not raw then return 0 end
local v = tonumber(raw)
if not v or v <= 1 then
    redis.call("DEL", KEYS[1])
    return 0
end
local nv = v - 1
local ttl = redis.call("TTL", KEYS[1])
if ttl > 0 then
    redis.call("SET", KEYS[1], nv, "EX", ttl)
else
    redis.call("SET", KEYS[1], nv, "EX", tonumber(ARGV[1]))
end
return nv
"""


def _redis_eval(script: str, key: str, *args: int) -> Any | None:
    backend = getattr(cache, "_cache", None)
    get_client = getattr(backend, "get_client", None)
    if not callable(get_client):
        return None
    raw_key = cache.make_and_validate_key(key)
    client = get_client(raw_key, write=True)
    return client.eval(script, 1, raw_key, *args)


def _approved_section_id_sync(user: Any) -> int | None:
    if not isinstance(user, User) or not user.is_authenticated or not user.is_active:
        return None
    if user.role != Role.STUDENT or user.must_change_password:
        return None
    membership = Membership.objects.approved().filter(student=user).first()
    return membership.section_id if membership else None


class StudentConsumer(AsyncJsonWebsocketConsumer):  # type: ignore[misc]
    groups_joined: list[str]
    expiry: asyncio.TimerHandle | None = None
    slot_key: str | None = None

    async def connect(self) -> None:
        self.groups_joined = []
        user = self.scope.get("user")
        accepted = False
        try:
            section_id = await database_sync_to_async(_approved_section_id_sync)(user)
            if section_id is None:
                await self.close(code=CLOSE_FORBIDDEN)
                return
            if not await self._claim_slot(user.pk):
                await self.close(code=CLOSE_TOO_MANY)
                return
            for group in (section_group(section_id), user_group(user.pk)):
                await self.channel_layer.group_add(group, self.channel_name)
                self.groups_joined.append(group)
            # Tekshiruv va group_add orasida a'zolik bekor qilinsa, `force.close` hali guruhda
            # bo'lmagan kanalga yuborilib yo'qoladi. Shuning uchun qo'shilgandan keyin qayta
            # tekshiramiz (I1-15).
            if await database_sync_to_async(_approved_section_id_sync)(user) != section_id:
                await self.close(code=CLOSE_FORBIDDEN)
                return
            await self.accept()
            accepted = True
        except Exception:  # DB yoki Redis ishlamayapti - toza yopish
            logger.exception("realtime.connect_failed", extra={"event": "realtime.connect_failed"})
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

    async def _claim_slot(self, user_id: int) -> bool:
        """#95: foydalanuvchi bo'yicha ochiq ulanishlar hisoblagichi (Redis); TTL yangilanadi."""
        key = f"ws:conn:{user_id}"
        res = await sync_to_async(_redis_eval)(
            _CLAIM_SLOT_LUA, key, MAX_CONNECTIONS_PER_USER, SLOT_TTL_SECONDS
        )
        if res is not None:
            if int(res) <= 0:
                return False
            self.slot_key = key
            return True
        await cache.aadd(key, 0, timeout=SLOT_TTL_SECONDS)
        val = await cache.aincr(key)
        await cache.aset(key, val, timeout=SLOT_TTL_SECONDS)
        if val > MAX_CONNECTIONS_PER_USER:
            await cache.aset(key, max(val - 1, 0), timeout=SLOT_TTL_SECONDS)
            return False
        self.slot_key = key
        return True

    async def _release(self) -> None:
        key, self.slot_key = self.slot_key, None
        if key is None:
            return
        res = await sync_to_async(_redis_eval)(_RELEASE_SLOT_LUA, key, SLOT_TTL_SECONDS)
        if res is not None:
            return
        current = await cache.aget(key)
        if current is None or int(current) <= 1:
            await cache.adelete(key)
        else:
            with contextlib.suppress(ValueError):
                await cache.adecr(key)

    async def _cleanup(self) -> None:
        await self._release()
        if self.expiry is not None:
            self.expiry.cancel()
            self.expiry = None
        groups, self.groups_joined = list(getattr(self, "groups_joined", [])), []
        for group in groups:
            with contextlib.suppress(Exception):
                await self.channel_layer.group_discard(group, self.channel_name)

    async def disconnect(self, code: int) -> None:
        await self._cleanup()

    async def receive(self, text_data: str | None = None, bytes_data: bytes | None = None) -> None:
        return  # mijoz freymlari o'qilmaydi va parse qilinmaydi

    async def window_changed(self, event: dict[str, Any]) -> None:
        await self.send_json(event)

    async def submission_status(self, event: dict[str, Any]) -> None:
        """AGR-04: o'z urinishi holati va navbatdagi o'rni (faqat `user-<id>` guruhiga)."""
        await self.send_json(event)

    async def monitor_message(self, event: dict[str, Any]) -> None:
        """MON-05: o'qituvchidan shaxsiy xabar (faqat `user-<id>` guruhiga)."""
        await self.send_json(event)

    async def chat_message(self, event: dict[str, Any]) -> None:
        """COM-01: guruh chatidagi yangi xabar (`section-<id>` va xodimlar guruhiga)."""
        await self.send_json(event)

    async def chat_read(self, event: dict[str, Any]) -> None:
        """COM-08: o'qildi belgisi (faqat `user-<id>`, boshqa tab/qurilmalar uchun)."""
        await self.send_json(event)

    async def chat_hidden(self, event: dict[str, Any]) -> None:
        """COM-08: xabar faqat shu foydalanuvchida yashirildi."""
        await self.send_json(event)

    async def chat_state(self, event: dict[str, Any]) -> None:
        """COM-02: chat yopildi yoki ochildi."""
        await self.send_json(event)

    async def chat_lab_state(self, event: dict[str, Any]) -> None:
        """COM-04: laboratoriya izoh kanali ochildi yoki yopildi."""
        await self.send_json(event)

    async def announcements_changed(self, event: dict[str, Any]) -> None:
        """COM-03: guruh e'lonlari o'zgardi (mijoz ro'yxatni qayta oladi)."""
        await self.send_json(event)

    async def force_close(self, event: dict[str, Any]) -> None:
        await self.close(code=CLOSE_RECONNECT)
