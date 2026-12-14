"""RPT-03 (#312): faollik hodisalarini yig'ish — sessiya, qurilma, IP, onlayn vaqt, sahifa.

- Kirish/chiqish: `user_logged_in`/`user_logged_out` signallari (API va Django Admin uchun bir xil).
- Onlayn vaqt: sessiyaning `last_seen_at` i sahifa hodisasi va laboratoriya heartbeat'ida (MON-06)
  yangilanadi — ko'pi bilan `TOUCH_INTERVAL` da bir marta yoziladi (har heartbeat'da UPDATE emas).
- Sessiya kaliti saqlanmaydi, faqat SHA-256 xeshi (kalit — bearer credential).
- Sahifa yo'li: so'rov satri va fragment tashlanadi, token kabi segmentlar niqoblanadi.
AI'ga yuborilmaydi; saqlash muddati — `ACTIVITY_RETENTION_DAYS` (`tasks.purge_old_activity`).
"""

from __future__ import annotations

import hashlib
import ipaddress
import logging
import re
from datetime import timedelta
from typing import Any
from urllib.parse import parse_qs

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.net import client_ip
from apps.monitoring.models import PATH_MAX_LENGTH, ActivityEvent, ActivityKind, UserSession

logger = logging.getLogger("mlab.monitoring")

TOUCH_INTERVAL = timedelta(seconds=30)
# Bir sessiyada bir xil sahifa shu oraliqda qayta yozilmaydi (heartbeat jadvalni to'ldirmasin).
PAGE_VIEW_DEDUP = timedelta(minutes=10)
UA_MAX_LENGTH = 512
REDACTED = "[REDACTED]"

_PATH_RE = re.compile(r"^/[A-Za-z0-9/_.\-]*\Z")
# Uzun tasodifiy ko'rinadigan segment (token, kod) — saqlanmaydi.
_TOKENISH_RE = re.compile(r"^[A-Za-z0-9_\-]{24,}\Z")
_SECRET_PREFIXES = ("/join/",)
_LECTURE_RE = re.compile(r"^/topics/[A-Z][0-9]{2}\Z")
_STEP_RE = re.compile(r"^[0-9]{1,3}\Z")


def hash_session_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def device_from_user_agent(raw: str) -> tuple[str, str, str]:
    """(qurilma, brauzer, OS) — oddiy belgilar bo'yicha (yangi kutubxonasiz, taxminiy)."""
    ua = (raw or "")[:UA_MAX_LENGTH]
    if not ua.strip():
        return ("unknown", "", "")
    if "iPad" in ua or "Tablet" in ua:
        device = "tablet"
    elif "Mobi" in ua or "Android" in ua or "iPhone" in ua:
        device = "mobile"
    else:
        device = "desktop"
    if "Edg/" in ua:
        browser = "Edge"
    elif "OPR/" in ua:
        browser = "Opera"
    elif "Firefox/" in ua:
        browser = "Firefox"
    elif "Chrome/" in ua:
        browser = "Chrome"
    elif "Safari/" in ua:
        browser = "Safari"
    else:
        browser = ""
    if "Windows" in ua:
        os_name = "Windows"
    elif "Android" in ua:
        os_name = "Android"
    elif "iPhone" in ua or "iPad" in ua:
        os_name = "iOS"
    elif "Mac OS X" in ua:
        os_name = "macOS"
    elif "Linux" in ua:
        os_name = "Linux"
    else:
        os_name = ""
    return (device, browser, os_name)


def normalize_path(raw: str) -> str:
    """Brauzer sahifa yo'li: faqat yo'l qismi; noto'g'ri bo'lsa ValueError.

    Yagona istisno (RPT-06, #568): ma'ruza sahifasining `?step=N` (1-3 raqam) qadami saqlanadi —
    "Talaba kartasi" lentasida "Ma'ruza M04, 3-qadam". Boshqa query va fragment tashlanadi.
    """
    path, _sep, rest = raw.partition("?")
    path = path.split("#", 1)[0]
    if len(path) > PATH_MAX_LENGTH or not _PATH_RE.match(path):
        raise ValueError("Sahifa yo'li noto'g'ri.")
    for prefix in _SECRET_PREFIXES:
        if path.startswith(prefix):
            return prefix + REDACTED
    parts = [REDACTED if _TOKENISH_RE.match(p) else p for p in path.split("/")]
    path = "/".join(parts)
    if _LECTURE_RE.match(path):
        step = parse_qs(rest.split("#", 1)[0]).get("step", [""])[0]
        if _STEP_RE.match(step):
            return f"{path}?step={step}"
    return path


def _ip(request: Any) -> str | None:
    raw = client_ip(request).split("/", 1)[0]  # IPv6 — /64 tarmoq manzili
    try:
        return str(ipaddress.ip_address(raw))
    except ValueError:
        return None


def _session_key(request: Any) -> str | None:
    session = getattr(request, "session", None)
    key = getattr(session, "session_key", None)
    return key if isinstance(key, str) and key else None


def _create_session(request: Any, user: User, key_hash: str) -> UserSession:
    device, browser, os_name = device_from_user_agent(str(request.META.get("HTTP_USER_AGENT", "")))
    try:
        with transaction.atomic():
            return UserSession.objects.create(
                user=user,
                session_key_hash=key_hash,
                ip=_ip(request),
                device=device,
                browser=browser,
                os=os_name,
            )
    except IntegrityError:
        # Parallel so'rov allaqachon yaratgan (unikal xesh).
        return UserSession.objects.get(session_key_hash=key_hash)


def start_session(request: Any, user: User) -> None:
    key = _session_key(request)
    session = _create_session(request, user, hash_session_key(key)) if key else None
    ActivityEvent.objects.create(user=user, session=session, kind=ActivityKind.LOGIN)


def end_session(request: Any, user: User) -> None:
    key = _session_key(request)
    session = None
    if key:
        now = timezone.now()
        session = UserSession.objects.filter(session_key_hash=hash_session_key(key)).first()
        if session is not None and session.ended_at is None:
            UserSession.objects.filter(pk=session.pk, ended_at__isnull=True).update(
                ended_at=now, last_seen_at=max(now, session.last_seen_at)
            )
    ActivityEvent.objects.create(user=user, session=session, kind=ActivityKind.LOGOUT)


def touch_session(request: Any) -> int | None:
    """Joriy sessiya faolligini yangilaydi (yo'q bo'lsa yaratadi); sessiya id yoki None."""
    user = getattr(request, "user", None)
    key = _session_key(request)
    if key is None or not isinstance(user, User):
        return None
    key_hash = hash_session_key(key)
    row = (
        UserSession.objects.filter(session_key_hash=key_hash)
        .values_list("pk", "last_seen_at", "ended_at")
        .first()
    )
    if row is None:
        # Deploy'dan oldin kirgan foydalanuvchi: sessiya yozuvi birinchi faollikda.
        return _create_session(request, user, key_hash).pk
    pk, last_seen, ended = row
    now = timezone.now()
    if ended is None and now - last_seen >= TOUCH_INTERVAL:
        UserSession.objects.filter(pk=pk, ended_at__isnull=True).update(last_seen_at=now)
    return int(pk)


def record_page_view(request: Any, user: User, path: str) -> None:
    session_id = touch_session(request)
    recent = ActivityEvent.objects.filter(
        user=user,
        session_id=session_id,
        kind=ActivityKind.PAGE_VIEW,
        at__gte=timezone.now() - PAGE_VIEW_DEDUP,
    ).order_by("-at", "-id")
    if recent.values_list("path", flat=True).first() == path:
        return  # o'sha sahifada davom etmoqda — onlayn vaqt sessiyada yangilandi
    ActivityEvent.objects.create(
        user=user, session_id=session_id, kind=ActivityKind.PAGE_VIEW, path=path
    )


def best_effort(func: Any, *args: Any) -> None:
    """Faollik yozuvi asosiy harakatni (kirish, chiqish, heartbeat) hech qachon buzmaydi."""
    try:
        with transaction.atomic():
            func(*args)
    except Exception:
        logger.exception("activity.record_failed", extra={"event": "activity.record_failed"})
