"""Darajalar, ML unvonlari va nishonlar (GAM-02, GAM-03, #577; ADR-0013): chegara va shartlar.

Daraja — jami XP dan sof funksiya (`level_for`). Kurs ~22 mavzu, har biri ~70 XP (ma'ruza, test,
laboratoriya va ularning natijasi) + mustaqil ishlar, jami ~1 800 XP: "Junior ML Engineer" ~3 mavzu,
"ML Engineer" ~8, "ML Researcher" ~16 mavzudan keyin.
Unvonlar — SRS GAM-02 (atoqli nom, tarjima qilinmaydi).

Nishon shartlari (`service._grant_badges` tekshiradi, shu ro'yxat bilan bir xil):
- `first_lab` — birinchi rasmiy baholangan laboratoriya (XP ledger'ida `lab_submitted`);
- `perfect_lab` — laboratoriya rasmiy urinishida 100% ball;
- `perfect_quiz` — mavzu testida 100% natija;
- `five_lectures` — 5 ta ma'ruza oxirigacha ko'rilgan;
- `first_independent` — birinchi rasmiy baholangan mustaqil topshiriq;
- `streak_3_weeks` — ketma-ket 3 hafta (dushanba-yakshanba, Asia/Tashkent) XP hodisasi bor.
Preview (AGR-10), mashq va javob kutayotgan urinish XP hodisasi bermaydi — nishon ham bermaydi.
"""

from __future__ import annotations

from dataclasses import dataclass

from django.db import models
from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _


@dataclass(frozen=True)
class Level:
    number: int
    title: str
    min_xp: int
    next_xp: int | None  # keyingi daraja chegarasi; oxirgi darajada None


_DATA_EXPLORER = "Data Explorer"
_JUNIOR = "Junior ML Engineer"
_ENGINEER = "ML Engineer"
_RESEARCHER = "ML Researcher"

# (minimal XP, unvon) — qat'iy o'sadi, birinchisi 0.
_TABLE: tuple[tuple[int, str], ...] = (
    (0, _DATA_EXPLORER),
    (50, _DATA_EXPLORER),
    (120, _DATA_EXPLORER),
    (200, _JUNIOR),
    (300, _JUNIOR),
    (420, _JUNIOR),
    (560, _ENGINEER),
    (720, _ENGINEER),
    (900, _ENGINEER),
    (1100, _RESEARCHER),
    (1350, _RESEARCHER),
    (1600, _RESEARCHER),
)

LEVELS: tuple[Level, ...] = tuple(
    Level(
        number=i + 1,
        title=title,
        min_xp=min_xp,
        next_xp=_TABLE[i + 1][0] if i + 1 < len(_TABLE) else None,
    )
    for i, (min_xp, title) in enumerate(_TABLE)
)


def level_for(total: int) -> Level:
    """Jami XP bo'yicha daraja: chegaraga teng XP — yangi daraja."""
    if total < 0:
        raise ValueError(f"XP manfiy bo'lishi mumkin emas: {total}")
    current = LEVELS[0]
    for level in LEVELS:
        if total < level.min_xp:
            break
        current = level
    return current


class BadgeCode(models.TextChoices):
    """Nishonlar — API'da shu tartibda."""

    FIRST_LAB = "first_lab", _("Birinchi laboratoriya")
    PERFECT_LAB = "perfect_lab", _("100 ball")
    PERFECT_QUIZ = "perfect_quiz", _("A'lo test")
    FIVE_LECTURES = "five_lectures", _("Beshta ma'ruza")
    FIRST_INDEPENDENT = "first_independent", _("Mustaqil qadam")
    STREAK_3_WEEKS = "streak_3_weeks", _("Uch hafta ketma-ket")


FIVE_LECTURES = 5
STREAK_WEEKS = 3

BADGE_CONDITIONS: dict[str, Promise] = {
    BadgeCode.FIRST_LAB: _("Birinchi laboratoriya ishi rasmiy baholandi"),
    BadgeCode.PERFECT_LAB: _("Laboratoriya ishida 100% ball"),
    BadgeCode.PERFECT_QUIZ: _("Mavzu testida 100% natija"),
    BadgeCode.FIVE_LECTURES: _("5 ta ma'ruza oxirigacha o'qildi"),
    BadgeCode.FIRST_INDEPENDENT: _("Birinchi mustaqil topshiriq rasmiy baholandi"),
    BadgeCode.STREAK_3_WEEKS: _("Ketma-ket 3 hafta XP olindi"),
}
