"""MON-11 (#726): faol vaqt (time-on-task) — ikki heartbeat orasidagi vaqtni yig'ish.

Brauzer heartbeat'da `active` yuboradi: oxirgi 60 s da klaviatura, sichqoncha yoki kod ishga
tushirish bo'lgan va sahifa ko'rinib turgan. Oraliq faqat `active` bo'lsa va `MAX_GAP` dan
oshmasa qo'shiladi: yopilgan yoki uxlagan oyna, harakatsizlik hisoblanmaydi. Vaqt — server soati;
kunlik jami `DAILY_CAP` dan oshmaydi.

Oraliq **oldingi** heartbeat'ning faoliyatiga yoziladi: brauzer faoliyat almashganda darhol yangi
heartbeat yuboradi, undan oldingi vaqt esa eski sahifada o'tgan.

`active` ni brauzer aytadi, ya'ni talaba uni soxtalashtira oladi: bu son ballga ta'sir qilmaydi.
Yozish faqat `presence.touch` ichidan, talabaning `StudentPresence` qatori qulfi ostida chaqiriladi:
ikki tab bitta oraliqni ikki marta qo'sholmaydi va kunlik chegara parallel so'rovda ham saqlanadi.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from django.db.models import F, Sum
from django.utils import timezone

from apps.monitoring.models import ActiveTime

MAX_GAP = timedelta(seconds=90)
DAILY_CAP = timedelta(hours=8)


def add(
    student_id: int,
    section_id: int,
    *,
    kind: str,
    topic_id: int | None,
    since: datetime,
    now: datetime,
) -> int:
    """`since`..`now` oralig'ini qo'shadi; qo'shilgan soniyalar (0 — hisoblanmadi)."""
    if not timedelta(0) < now - since <= MAX_GAP:
        return 0
    day = timezone.localdate(now)
    today = ActiveTime.objects.filter(student_id=student_id, day=day)
    used = today.aggregate(total=Sum("seconds"))["total"] or 0
    delta = min(round((now - since).total_seconds()), int(DAILY_CAP.total_seconds()) - used)
    if delta <= 0:
        return 0
    key = {"section_id": section_id, "topic_id": topic_id, "kind": kind}
    if not today.filter(**key).update(seconds=F("seconds") + delta):
        ActiveTime.objects.create(student_id=student_id, day=day, seconds=delta, **key)
    return delta
