"""LAB-13 (#722): maslahat zinapoyasi — keyingi maslahat qachon ochilishini server hal qiladi.

1-maslahat (tushuncha) darhol; keyingilari oldingisi ochilgandan keyin `WAIT` vaqt o'tsa **yoki**
shu qadamda `FAILS` ta yangi xato bo'lsa. Xatolar — `LiveStatus.errors_on_step` (brauzer yuboradi,
MON-06): talaba uni sun'iy oshira oladi, lekin maslahat rasmiy ballga ta'sir qilmaydi, o'qituvchi
esa plitkada sonini ko'radi. Har ochilishda xatolar sanog'i yangidan boshlanadi (`errors_at`),
shuning uchun takroriy bosish keyingi bosqichni ochib yubormaydi.

O'xshash namuna 3-maslahatdan keyin yoki qadamda `EXAMPLE_FAILS` ta xatodan keyin ochiladi. Xato
orqali birinchi ko'rsatilgani `ExampleUnlock` ga yoziladi (#765): sanoq 0 ga tushsa ham yopilmaydi.
Ochilmagan matn javobga umuman qo'shilmaydi.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from django.db import transaction

from apps.grading.models import AssignmentStep, ExampleUnlock, HintUse, StudentAssignment
from apps.monitoring.models import LiveStatus
from apps.sections.models import Section

LEVELS = 3
WAIT = {2: timedelta(minutes=2), 3: timedelta(minutes=3)}
FAILS = {2: 1, 3: 2}
EXAMPLE_FAILS = 3


@dataclass(frozen=True)
class Next:
    level: int
    available: bool
    available_at: datetime | None  # None — hozir ochiq
    errors_left: int  # shuncha xatodan keyin vaqtni kutmasdan ochiladi


class HintLocked(Exception):
    def __init__(self, following: Next) -> None:
        super().__init__(following.level)
        self.next = following


class HintsExhausted(Exception):
    """Uchala maslahat ham ochilgan."""


def step_errors(student_id: int, section: Section, topic_code: str) -> tuple[str, int]:
    """Talabaning joriy qadami va undagi xatolar (jonli holatdan)."""
    row = (
        LiveStatus.objects.filter(student_id=student_id, section=section, topic__code=topic_code)
        .values_list("step", "errors_on_step")
        .first()
    )
    return row or ("", 0)


def following(uses: list[HintUse], errors: int, now: datetime) -> Next | None:
    """`uses` — shu qadamda ochilganlari, bosqich tartibida. Hammasi ochilgan bo'lsa — `None`."""
    level = len(uses) + 1
    if level > LEVELS:
        return None
    if not uses:
        return Next(level, True, None, 0)
    last = uses[-1]
    # Talaba qadamdan chiqib qaytsa jonli sanoq 0 dan boshlanadi — unda hammasi yangi.
    fresh = errors - last.errors_at if errors >= last.errors_at else errors
    left = max(0, FAILS[level] - fresh)
    at = last.at + WAIT[level]
    if left == 0 or now >= at:
        return Next(level, True, None, 0)
    return Next(level, False, at, left)


def example_earned(step: AssignmentStep, errors: int) -> bool:
    """Namuna hozirgi xatolar soni bilan ochiladimi (ochilsa — `keep_example` bilan yoziladi)."""
    return bool(step.example) and errors >= EXAMPLE_FAILS


def kept_examples(student_id: int, assignment_id: int, kind: str) -> set[str]:
    """Talabaga avval xato orqali ochilgan namunalar: qadam kalitlari."""
    return set(
        ExampleUnlock.objects.filter(
            student_assignment__student_id=student_id,
            student_assignment__assignment_id=assignment_id,
            kind=kind,
        ).values_list("step_key", flat=True)
    )


def keep_example(record: StudentAssignment, step: AssignmentStep) -> None:
    """Idempotent: ikki so'rov bir vaqtda kelsa ham bitta yozuv."""
    ExampleUnlock.objects.bulk_create(
        [ExampleUnlock(student_assignment=record, kind=step.kind, step_key=step.key)],
        ignore_conflicts=True,
    )


def state(
    step: AssignmentStep, uses: list[HintUse], errors: int, now: datetime, *, kept: bool
) -> dict[str, Any]:
    """Bitta qadamning talabaga ko'rinadigan holati — faqat ochilgan matnlar bilan.

    `kept` — namuna avval xatolar orqali ochilgan (`kept_examples`).
    """
    upcoming = following(uses, errors, now) if step.hints else None
    unlocked = bool(step.example) and (kept or len(uses) >= LEVELS or example_earned(step, errors))
    return {
        "key": step.key,
        "total": len(step.hints),
        "opened": [{"level": u.level, "text": step.hints[u.level - 1]} for u in uses if step.hints],
        "next": None
        if upcoming is None
        else {
            "level": upcoming.level,
            "available": upcoming.available,
            "available_at": upcoming.available_at,
            "errors_left": upcoming.errors_left,
        },
        "has_example": bool(step.example),
        "example": step.example if unlocked else None,
    }


def open_next(
    record: StudentAssignment, step: AssignmentStep, errors: int, now: datetime
) -> list[HintUse]:
    """Keyingi maslahatni ochadi va shu qadamda ochilganlarning hammasini qaytaradi.

    Yozuv qulf ostida: ikki tab bir vaqtda bossa, ikkinchisi yangi holatni ko'radi va kutadi.
    """
    with transaction.atomic():
        StudentAssignment.objects.select_for_update().only("pk").get(pk=record.pk)
        uses = list(
            HintUse.objects.filter(
                student_assignment=record, kind=step.kind, step_key=step.key
            ).order_by("level")
        )
        upcoming = following(uses, errors, now)
        if upcoming is None:
            raise HintsExhausted
        if not upcoming.available:
            raise HintLocked(upcoming)
        uses.append(
            HintUse.objects.create(
                student_assignment=record,
                kind=step.kind,
                step_key=step.key,
                level=upcoming.level,
                errors_at=errors,
                at=now,
            )
        )
    return uses
