"""Nazorat oynasi paytida bitta faol sessiya (AUTH-10, ACC-09; #574).

Talabaning (tasdiqlangan a'zo) guruhida nazorat rejimidagi kirish oynasi ochiq bo'lsa, yangi kirish
uning boshqa barcha sessiyalarini bekor qiladi: `User.session_epoch` oshadi -> eski sessiyalar
xeshi mos kelmaydi (Django va Channels `get_user` ularni anonim qiladi va sessiyani tozalaydi),
ochiq soketlar `force.close` bilan yopiladi. Boshqa paytda cheklov yo'q (kompyuter xonasida joy
almashish).

Tanlov (#574): oyna ochilgan lahzada emas, oyna paytidagi **keyingi kirishda** — oyna jadval
bo'yicha ochilganda server hodisasi yo'q, sessiya jadvali esa foydalanuvchi bo'yicha indekslanmagan.
"""

from __future__ import annotations

from datetime import datetime

from django.contrib.auth import HASH_SESSION_KEY
from django.db import transaction
from django.db.models import F
from django.http import HttpRequest
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.accounts.net import client_ip
from apps.audit import record
from apps.audit.models import Action
from apps.sections.models import AccessWindow, MembershipStatus, WindowMode
from apps.sections.realtime import close_user_sockets
from apps.sections.windows import window_state
from config.observability import mask_text


def proctored_window_open(user: User, at: datetime) -> AccessWindow | None:
    """Talabaning tasdiqlangan guruhida `at` lahzasida ochiq nazorat oynasi (bo'lmasa `None`)."""
    if user.role != Role.STUDENT:
        return None
    windows = (
        AccessWindow.objects.filter(
            proctored=True,
            section__memberships__student=user,
            section__memberships__status=MembershipStatus.APPROVED,
        )
        .exclude(mode=WindowMode.CLOSED)
        .order_by("pk")
    )
    return next((w for w in windows if window_state(w, at).status == "open"), None)


def end_other_sessions_if_proctored(request: HttpRequest, user: User) -> bool:
    """`login()` dan keyin chaqiriladi. Nazorat oynasi ochiq bo'lsa — joriy sessiyadan boshqalari
    bekor qilinadi va `True`. Audit va epoch bitta tranzaksiyada (iz yo'q bo'lsa, amal ham yo'q)."""
    window = proctored_window_open(user, timezone.now())
    if window is None:
        return False
    with transaction.atomic():
        User.objects.filter(pk=user.pk).update(session_epoch=F("session_epoch") + 1)
        user.refresh_from_db(fields=["session_epoch"])
        record(
            Action.SESSION_REPLACED_PROCTORED,
            actor=user,
            target=user,
            after={
                "ip": mask_text(client_ip(request)),
                "section": window.section_id,
                "topic": window.topic_id,
            },
        )
        # Joriy sessiya yangi xesh bilan qoladi. `update_session_auth_hash` emas: u kalitni yana
        # almashtiradi va RPT-03 faollik sessiyasi (`UserSession`, login'dagi kalit xeshi) uziladi.
        # Kalit `login()` da allaqachon yangilangan (session fixation'ga qarshi).
        request.session[HASH_SESSION_KEY] = user.get_session_auth_hash()
        close_user_sockets(user.pk)  # commit'dan keyin; mijozlar qayta ulanib tekshiriladi
    return True
