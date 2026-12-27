"""AI-10 (#766): o'qituvchi eslatmasining qaysi maydoni javobda to'siladi, qaysisi ochiq."""

from __future__ import annotations

import pytest

from apps.tutor import guard, ladder
from apps.tutor.context import Notes, Situation, Task
from apps.tutor.providers import model_reply

# To'qima matnlar: haqiqiy eslatma public repoga yozilmaydi.
OUTLINE = "avval bo'sh kataklarni sanang keyin o'rtacha qiymat bilan to'ldirib natijani tekshiring"
GOAL = "talaba bo'sh qiymatlarni topish va ularni to'ldirish usulini tanlashni o'rganadi"
MISTAKE = "to'ldirilgan ustun qaytarilgan jadvalga yozilmay eski jadval bilan ishlash davom etadi"


def _problem(answer: str, outline: str = OUTLINE, **task: object) -> str | None:
    notes = Notes(goal=GOAL, misconceptions=(MISTAKE,), outline=outline)
    situation = Situation(
        ladder.Help(1, None),
        Task(title="T", statement=str(task.get("statement", "Shart")), notes=notes),
    )
    limits = guard.limits(situation, "")
    return guard._check(model_reply(answer), None, limits).problem


@pytest.mark.parametrize(
    "answer",
    [
        f"Reja shunday: {OUTLINE}.",
        "Shunday qiling: KEYIN o'rtacha, qiymat -- bilan to'ldirib!",  # 6 so'zlik bo'lak
        OUTLINE.replace("'", "ʻ"),
        OUTLINE.replace("'", "’"),
        OUTLINE.replace("'", "`"),
        OUTLINE.replace(" ", "\n- "),
    ],
)
def test_ai_10_outline_piece_is_blocked(answer: str) -> None:
    assert _problem(answer) == "outline"


def test_ai_10_apostrophe_in_outline_itself_does_not_matter() -> None:
    assert _problem(OUTLINE, outline=OUTLINE.replace("'", "ʻ")) == "outline"


def test_ai_10_outline_shorter_than_piece_is_blocked_whole() -> None:
    short = "saralang keyin birinchisini oling"
    assert _problem(f"Bunday: {short}.", outline=short) == "outline"
    assert _problem("Avval ro'yxatni saralang, natijaga qarang.", outline=short) is None


@pytest.mark.parametrize("answer", [GOAL, MISTAKE])
def test_ai_10_goal_and_misconceptions_are_open(answer: str) -> None:
    """Ustoz qadam maqsadini va keng tarqalgan xatoni tushuntirishi kerak — ular sir emas."""
    assert _problem(answer) is None


@pytest.mark.parametrize(
    "answer",
    [
        "Avval bo'sh kataklarni sanab ko'ring: nechta chiqdi?",
        "O'rtacha qiymat bilan to'ldirish qachon noto'g'ri natija beradi?",
        "Natijani tekshiring: jadvalda bo'sh katak qoldimi?",
    ],
)
def test_ai_10_ordinary_explanation_is_not_blocked(answer: str) -> None:
    assert _problem(answer) is None


def test_ai_10_outline_words_already_in_statement_are_open() -> None:
    assert _problem(OUTLINE, statement=f"Topshiriq: {OUTLINE.replace(chr(39), 'ʻ')}") is None


def test_ai_10_one_or_two_word_outline_does_not_block_every_answer() -> None:
    assert _problem("Bu yerda groupby nima qiladi?", outline="groupby") is None
    assert _problem("Bu yerda groupby nima qiladi?", outline="") is None
