"""Suhbatlar ro'yxati va shaxsiy holat (COM-07, COM-08; #573): o'qilmaganlar, mute, pin, yashirish.

Suhbat kaliti foydalanuvchiga nisbatan (frontend `chat.ts` bilan bir xil):
- `section` — guruh chati (doim ro'yxatda);
- `direct:<ID,...>` — shaxsiy suhbat: xabar muallifi va qabul qiluvchilaridan o'zidan boshqalari,
  o'sish tartibida;
- `lab:<mavzu>` — laboratoriya izohlari.

O'qilmagan — boshqa odamning o'chirilmagan, menda yashirilmagan, `last_read_id` dan keyingi xabari.
Ro'yxat so'rovlari soni suhbatlar soniga bog'liq emas: guruh, lab va shaxsiy — bitta GROUP BY
(shaxsiy suhbat `ChatMessage.participants` bo'yicha, #673), oxirgi xabarlar — bitta so'rov.
O'qilgan qatorlar ham xabarlar soniga emas, suhbatlar soniga bog'liq.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from django.db import transaction
from django.db.models import (
    BigIntegerField,
    Case,
    Count,
    Exists,
    F,
    Max,
    OuterRef,
    Q,
    QuerySet,
    Value,
    When,
)
from django.db.models.functions import Greatest

from apps.accounts.models import User
from apps.chat.models import (
    THREAD_KEY_REGEX,
    ChatMessage,
    ChatMessageHidden,
    ChatMessageRecipient,
    ChatThreadState,
    MessageScope,
    participants_key,
)
from apps.courses.models import Topic
from apps.sections.models import Membership, Section

SECTION = "section"
_KEY = re.compile(THREAD_KEY_REGEX)


class InvalidThread(ValueError):
    """Kalit formati noto'g'ri yoki ishtirokchilar guruhda emas (400)."""


class UnknownTopic(LookupError):
    """`lab:` kalitidagi mavzu guruh kursida yo'q (404)."""


def direct_key(participant_ids: Iterable[int], viewer_id: int) -> str:
    peers = sorted(set(participant_ids) - {viewer_id})
    return "direct:" + ",".join(str(i) for i in peers)


def stored_participants(key: str, viewer_id: int) -> str:
    """`direct:<ID,...>` kaliti → `ChatMessage.participants` qiymati (viewer qo'shiladi, #673)."""
    return participants_key([*(int(x) for x in key[7:].split(",")), viewer_id])


def message_key(
    scope: str, topic_code: str | None, participant_ids: Iterable[int], viewer: int
) -> str:
    if scope == MessageScope.SECTION:
        return SECTION
    if scope == MessageScope.LAB:
        return f"lab:{topic_code}"
    return direct_key(participant_ids, viewer)


def visible_messages(
    section: Section, viewer: User, *, include_hidden: bool = False
) -> QuerySet[ChatMessage]:
    """Foydalanuvchi ko'radigan xabarlar: guruh va lab — hammasi, shaxsiy — ishtirok etganlari.

    "Faqat menda o'chirilgan" xabarlar chiqarib tashlanadi.
    """
    mine = ChatMessageRecipient.objects.filter(message_id=OuterRef("pk"), user=viewer)
    rows = ChatMessage.objects.filter(section=section).filter(
        Q(scope__in=[MessageScope.SECTION, MessageScope.LAB]) | Q(author=viewer) | Exists(mine)
    )
    return rows if include_hidden else rows.exclude(Exists(hidden_by(viewer)))


def hidden_by(viewer: User) -> QuerySet[ChatMessageHidden]:
    return ChatMessageHidden.objects.filter(user=viewer, message_id=OuterRef("pk"))


@dataclass
class Thread:
    key: str
    last_id: int | None = None
    unread: int = 0


def list_threads(
    section: Section, viewer: User
) -> tuple[list[Thread], dict[str, ChatThreadState], dict[int, ChatMessage]]:
    """Suhbatlar (pin'lar tepada, keyin oxirgi xabar bo'yicha), holatlar va oxirgi xabarlar."""
    states = {s.thread_key: s for s in ChatThreadState.objects.filter(user=viewer, section=section)}

    def read(key: str) -> int:
        state = states.get(key)
        return state.last_read_id if state else 0

    base = visible_messages(section, viewer)
    threads: dict[str, Thread] = {SECTION: Thread(SECTION)}
    threshold = Case(
        When(scope=MessageScope.SECTION, then=Value(read(SECTION))),
        *[
            When(topic__code=key[4:], then=Value(state.last_read_id))
            for key, state in states.items()
            if key.startswith("lab:")
        ],
        *[
            When(
                scope=MessageScope.DIRECT,
                participants=stored_participants(key, viewer.pk),
                then=Value(state.last_read_id),
            )
            for key, state in states.items()
            if key.startswith("direct:")
        ],
        default=Value(0),
        output_field=BigIntegerField(),
    )
    unread = Q(id__gt=threshold, deleted_at__isnull=True) & ~Q(author=viewer)
    # Guruh va lab'da `participants` bo'sh; shaxsiyda u viewer'ni ham o'z ichiga oladi (ko'rinadigan
    # shaxsiy xabarda viewer muallif yoki qabul qiluvchi), shuning uchun kalitga bir qiymatli mos.
    grouped = (
        base.values("scope", "topic__code", "participants")
        .order_by()
        .annotate(last=Max("id"), unread=Count("id", filter=unread))
    )
    for row in grouped:
        ids = [int(x) for x in row["participants"].split(",")] if row["participants"] else []
        key = message_key(row["scope"], row["topic__code"], ids, viewer.pk)
        threads[key] = Thread(key, row["last"], row["unread"])

    last_ids = [t.last_id for t in threads.values() if t.last_id]
    last = {
        m.pk: m
        for m in ChatMessage.objects.filter(pk__in=last_ids)
        .select_related("author", "author__profile_photo", "topic")
        .prefetch_related("recipient_links")
    }
    ordered = sorted(
        threads.values(),
        key=lambda t: (not (states.get(t.key) and states[t.key].pinned), -(t.last_id or 0), t.key),
    )
    return ordered, states, last


def _participants(section: Section) -> set[int]:
    ids = set(
        Membership.objects.approved().filter(section=section).values_list("student_id", flat=True)
    )
    ids.add(section.instructor_id)
    return ids


def validate_key(section: Section, viewer: User, key: str) -> str:
    """Kalit shu foydalanuvchi uchun mumkin bo'lgan suhbatmi (IDOR: boshqa guruh, begona ID)."""
    if not _KEY.fullmatch(key):
        raise InvalidThread("Suhbat kaliti noto'g'ri.")
    if key.startswith("lab:"):
        if not Topic.objects.filter(course_id=section.course_id, code=key[4:]).exists():
            raise UnknownTopic
    elif key.startswith("direct:"):
        ids = [int(x) for x in key[7:].split(",")]
        if ids != sorted(set(ids)) or viewer.pk in ids:
            raise InvalidThread(
                "Ishtirokchilar o'sish tartibida, takrorsiz va o'zingizsiz bo'lsin."
            )
        allowed = _participants(section) | {viewer.pk}
        if not set(ids) <= allowed:
            raise InvalidThread("Faqat guruh a'zolari va o'qituvchi bilan suhbat.")
    return key


def update_state(
    section: Section,
    viewer: User,
    key: str,
    *,
    last_read_id: int | None = None,
    muted: bool | None = None,
    pinned: bool | None = None,
) -> ChatThreadState:
    """Holatni yangilaydi (yo'q bo'lsa yaratadi). `last_read_id` faqat oldinga siljiydi va guruhdagi
    eng katta xabar ID'sidan oshmaydi."""
    values: dict[str, Any] = {}
    if muted is not None:
        values["muted"] = muted
    if pinned is not None:
        values["pinned"] = pinned
    with transaction.atomic():
        state, _ = ChatThreadState.objects.get_or_create(
            user=viewer, section=section, thread_key=key
        )
        if last_read_id is not None:
            newest = ChatMessage.objects.filter(section=section).aggregate(m=Max("id"))["m"] or 0
            values["last_read_id"] = Greatest(F("last_read_id"), Value(min(last_read_id, newest)))
        if values:
            ChatThreadState.objects.filter(pk=state.pk).update(**values)
            state.refresh_from_db()
    return state


def hide(section: Section, viewer: User, message_id: int) -> bool:
    """ "Faqat menda o'chirish". Ko'rinmaydigan xabar — `False` (404). Takror — o'zgarishsiz."""
    rows = visible_messages(section, viewer, include_hidden=True)
    message = rows.filter(pk=message_id).only("id").first()
    if message is None:
        return False
    ChatMessageHidden.objects.get_or_create(user=viewer, message=message)
    return True


def muted_direct(section_id: int, user_ids: Iterable[int]) -> set[tuple[int, str]]:
    """WS uchun: (foydalanuvchi, kalit) juftlari — shaxsiy suhbatlar ovozsiz qilingan."""
    return set(
        ChatThreadState.objects.filter(
            section_id=section_id,
            user_id__in=list(user_ids),
            muted=True,
            thread_key__startswith="direct:",
        ).values_list("user_id", "thread_key")
    )


def unread_count(section: Section, viewer: User, key: str, last_read_id: int) -> int:
    """Bitta suhbatdagi o'qilmaganlar (holat o'zgargandan keyingi javob uchun)."""
    rows = visible_messages(section, viewer).filter(id__gt=last_read_id, deleted_at__isnull=True)
    rows = rows.exclude(author=viewer)
    if key == SECTION:
        return rows.filter(scope=MessageScope.SECTION).count()
    if key.startswith("lab:"):
        return rows.filter(scope=MessageScope.LAB, topic__code=key[4:]).count()
    return rows.filter(
        scope=MessageScope.DIRECT, participants=stored_participants(key, viewer.pk)
    ).count()
